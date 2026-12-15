"""Frozen finite-cohort partition and abstract routing study; CPU only."""

import ast
import hashlib
import gzip
import itertools
import json
import math
import os
from pathlib import Path
import subprocess
import time
import traceback
import zipfile

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.converters import circuit_to_dag
from qiskit.transpiler import CouplingMap

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "sources/code/compilers/FPQAC/fpqac_generic_compiler.py"
SOURCE_HASH = "cb52f4cfe9f429c1418f26b73b327c89fabb28eb6f355a8598f1f729042f7eaa"
BASIS = ["cz", "id", "u2", "u1", "u3"]


def write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def author_method():
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SOURCE_HASH
    tree = ast.parse(SOURCE.read_text())
    cls = next(x for x in tree.body if isinstance(x, ast.ClassDef) and x.name == "FPQACGenericCompiler")
    method = next(x for x in cls.body if isinstance(x, ast.FunctionDef) and x.name == "heuristic_partition")
    module = ast.Module(body=[method], type_ignores=[])
    env = {"np": np, "QuantumCircuit": QuantumCircuit, "circuit_to_dag": circuit_to_dag}
    exec(compile(module, str(SOURCE), "exec"), env)
    return env["heuristic_partition"]


def weighted_graph(circuit):
    filtered = QuantumCircuit(circuit.num_qubits)
    for instruction in circuit:
        if instruction[0].num_qubits == 2:
            filtered.append(instruction[0], [circuit.find_bit(q).index for q in instruction[1]])
    layers = [[list(map(lambda q: filtered.find_bit(q).index, pair))
               for pair in layer["partition"]] for layer in circuit_to_dag(filtered).layers()]
    count = len(layers)
    assert count > 0, "No two-qubit DAG layers; retain this protocol failure"
    weights = {}
    matrix = np.zeros((circuit.num_qubits, circuit.num_qubits))
    decay = 1.0
    for level, pairs in enumerate(layers):
        for a, b in pairs:
            assert a != b
            pair = tuple(sorted((a, b)))
            weights[pair] = weights.get(pair, 0) + 9**level * 10**(count - 1 - level)
            matrix[a][b] += decay
            matrix[b][a] += decay
        decay *= 0.9
    edges = [(a, b, weight) for (a, b), weight in sorted(weights.items())]
    denominator = 10**(count - 1)
    for a, b, weight in edges:
        assert math.isclose(matrix[a][b], weight / denominator, abs_tol=1e-10, rel_tol=1e-12)
    return layers, edges, denominator


def score(partition, edges):
    return sum(w for a, b, w in edges if partition[a] != partition[b])


def canonical(partition, capacity):
    layout = [None] * len(partition)
    for group in range(3):
        for slot, vertex in enumerate(i for i, label in enumerate(partition) if label == group):
            layout[vertex] = group * capacity + slot
    return layout


def exchange(start, edges, capacity):
    current = list(start)
    history = []
    while True:
        before = score(current, edges)
        candidates = []
        sizes = [current.count(group) for group in range(3)]
        for vertex in range(len(current)):
            for group in range(3):
                if current[vertex] == group or sizes[group] >= capacity:
                    continue
                changed = current.copy()
                changed[vertex] = group
                gain = score(changed, edges) - before
                if gain > 0:
                    candidates.append((gain, (0, vertex, group), changed))
        for a in range(len(current)):
            for b in range(a + 1, len(current)):
                if current[a] == current[b]:
                    continue
                changed = current.copy()
                changed[a], changed[b] = changed[b], changed[a]
                gain = score(changed, edges) - before
                if gain > 0:
                    candidates.append((gain, (1, a, b), changed))
        if not candidates:
            return current, history
        gain, operation, changed = min(candidates, key=lambda item: (-item[0], item[1]))
        history.append({"operation": operation, "before": str(before), "gain": str(gain), "after": str(before + gain)})
        current = changed


def optimum(n, capacity, edges):
    best = -1
    chosen = None
    ties = 0
    feasible = 0
    for partition in itertools.product(range(3), repeat=n):
        if any(partition.count(group) > capacity for group in range(3)):
            continue
        feasible += 1
        value = score(partition, edges)
        if value > best:
            best, chosen, ties = value, list(partition), 1
        elif value == best:
            ties += 1
    return chosen, best, feasible, ties


def gate_trace_audit(original, routed, layout, coupling):
    """Check SWAP token movement and per-wire logical operation order."""
    tokens = {physical: logical for logical, physical in enumerate(layout)}
    pending = [[] for _ in original.qubits]
    gates = []
    for index, instruction in enumerate(original.data):
        op, qubits, clbits = instruction
        if op.name == "barrier":
            continue
        logical = [original.find_bit(q).index for q in qubits]
        classical = [original.find_bit(c).index for c in clbits]
        index = len(gates)
        gates.append((op.name, list(op.params), logical, classical))
        for q in logical:
            pending[q].append(index)
    cursors = [0] * len(pending)
    consumed = set()
    edge_set = set(map(tuple, coupling))
    swaps = 0
    for instruction in routed.data:
        op, qubits, clbits = instruction
        if op.name == "barrier":
            continue
        physical = [routed.find_bit(q).index for q in qubits]
        if op.name == "swap":
            a, b = physical
            assert (a, b) in edge_set
            tokens[a], tokens[b] = tokens.get(b), tokens.get(a)
            swaps += 1
            continue
        logical = [tokens.get(q) for q in physical]
        assert all(q is not None for q in logical), (op.name, "unexplained ancillary operation")
        assert logical, "Unexpected zero-wire operation"
        indices = [pending[q][cursors[q]] for q in logical]
        assert len(set(indices)) == 1, (op.name, "logical order changed", indices)
        index = indices[0]
        assert index not in consumed
        name, parameters, expected, classical = gates[index]
        assert (name, expected, classical) == (op.name, logical, [routed.find_bit(c).index for c in clbits])
        assert len(parameters) == len(op.params)
        assert all(abs(float(a) - float(b)) <= 1e-12 for a, b in zip(parameters, op.params))
        if len(physical) == 2 and op.name != "barrier":
            assert tuple(physical) in edge_set
        for q in logical:
            cursors[q] += 1
        consumed.add(index)
    assert len(consumed) == len(gates) and all(cursors[q] == len(pending[q]) for q in range(len(pending)))
    return {"passed": True, "original_operations_consumed": len(consumed), "physical_swaps_audited": swaps}


def run(output):
    output.mkdir(exist_ok=False)
    start = time.monotonic()
    write(output / "execution-status.json", {"state": "running", "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()})
    cases = []
    try:
        literal = author_method()
        cohort = json.loads((ROOT / "COHORT.json").read_text())["circuits"]
        archive = zipfile.ZipFile(ROOT / "sources/atomique-artifact.zip")
        for circuit_number, item in enumerate(cohort):
            raw = archive.read(item["path"])
            assert hashlib.sha256(raw).hexdigest() == item["sha256"]
            source = QuantumCircuit.from_qasm_str(raw.decode())
            assert source.num_qubits == item["qubits"]
            circuit = transpile(source, basis_gates=BASIS, optimization_level=3, seed_transpiler=0)
            layers, edges, denominator = weighted_graph(circuit)
            for regime, capacity in [("tight", math.ceil(source.num_qubits / 3)), ("loose", source.num_qubits)]:
                n = source.num_qubits
                rows = np.ones(3, dtype=int)
                cols = np.full(3, capacity, dtype=int)
                literal_layouts = [list(map(int, literal(None, circuit, 2, rows, cols, 0.9, seed))) for seed in range(16)]
                partitions = [[slot // capacity for slot in layout] for layout in literal_layouts]
                for layout, partition in zip(literal_layouts, partitions):
                    assert len(set(layout)) == n and all(0 <= slot < 3 * capacity for slot in layout)
                    assert all(partition.count(group) <= capacity for group in range(3))
                best_seed = max(range(16), key=lambda seed: (score(partitions[seed], edges), -seed))
                changed, steps = exchange(partitions[0], edges, capacity)
                exact, best, feasible, ties = optimum(n, capacity, edges)
                arms = {
                    "literal_seed0": (partitions[0], literal_layouts[0]),
                    "canonical_seed0": (partitions[0], canonical(partitions[0], capacity)),
                    "exchange": (changed, canonical(changed, capacity)),
                    "best16": (partitions[best_seed], canonical(partitions[best_seed], capacity)),
                    "cut_optimum": (exact, canonical(exact, capacity)),
                }
                coupling = [(a, b) for a in range(3 * capacity) for b in range(3 * capacity) if a // capacity != b // capacity]
                result = {}
                for name, (partition, layout) in arms.items():
                    routed = transpile(circuit, basis_gates=BASIS + ["swap"], coupling_map=CouplingMap(coupling),
                                       initial_layout=layout, routing_method="sabre", optimization_level=0, seed_transpiler=0)
                    audit = gate_trace_audit(circuit, routed, layout, coupling)
                    operations = dict(routed.count_ops())
                    evidence_dir = output / "circuits"
                    evidence_dir.mkdir(exist_ok=True)
                    prefix = f"{circuit_number:03d}-{regime}"
                    if name == "literal_seed0":
                        (evidence_dir / f"{prefix}-input.qasm.gz").write_bytes(gzip.compress(circuit.qasm().encode(), mtime=0))
                    routed_bytes = gzip.compress(routed.qasm().encode(), mtime=0)
                    (evidence_dir / f"{prefix}-{name}.qasm.gz").write_bytes(routed_bytes)
                    result[name] = {"partition": partition, "layout": layout, "cut_numerator": str(score(partition, edges)),
                                    "cz_equivalent": operations.get("cz", 0) + 3 * operations.get("swap", 0),
                                    "operations": operations, "depth": routed.depth(), "audit": audit,
                                    "routed_qasm_sha256": hashlib.sha256(routed_bytes).hexdigest()}
                cases.append({"id": f"{circuit_number:03d}-{regime}", "benchmark": item["path"], "sha256": item["sha256"],
                              "qubits": n, "regime": regime, "capacity": capacity, "layers": layers,
                              "edges": [[a, b, str(w)] for a, b, w in edges], "denominator": str(denominator),
                              "greedy_seeds": [{"seed": seed, "partition": partition, "literal_layout": literal_layouts[seed],
                                                "cut_numerator": str(score(partition, edges))} for seed, partition in enumerate(partitions)],
                              "best_seed": best_seed, "exchange_steps": steps, "optimum": {"numerator": str(best), "feasible": feasible, "ties": ties},
                              "arms": result})
                print(json.dumps({"completed_cases": len(cases), "planned_cases": 2 * len(cohort)}), flush=True)
        write(output / "cases.json", cases)
        write(output / "execution-status.json", {"state": "terminal_complete", "cases": len(cases), "elapsed_seconds": time.monotonic() - start})
    except Exception:
        write(output / "partial-cases.json", cases)
        write(output / "execution-status.json", {"state": "terminal_failed", "cases_completed": len(cases), "error": traceback.format_exc(), "elapsed_seconds": time.monotonic() - start})
        raise


if __name__ == "__main__":
    import sys
    assert all(os.environ.get(key) == "1" for key in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"])
    run(ROOT / sys.argv[1])
