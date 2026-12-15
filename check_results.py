"""Independent enumeration, exact arithmetic and saved gate-trace checks."""

import gzip
import hashlib
import json
import math
from collections import Counter
from fractions import Fraction
from pathlib import Path
import sys

from qiskit import QuantumCircuit
from qiskit.converters import circuit_to_dag

ROOT = Path(__file__).resolve().parent


def intra(labels, weights):
    return sum(weight for (a, b), weight in weights.items() if labels[a] == labels[b])


def enumerate_feasible(n, cap):
    # Recursive capacity-pruned traversal, separate from runner's product/filter.
    labels = []
    sizes = [0, 0, 0]

    def visit():
        if len(labels) == n:
            yield tuple(labels)
            return
        for group in range(3):
            if sizes[group] < cap:
                labels.append(group)
                sizes[group] += 1
                yield from visit()
                sizes[group] -= 1
                labels.pop()
    yield from visit()


def neighbors(labels, cap):
    for a in range(len(labels)):
        for group in range(3):
            if group != labels[a] and labels.count(group) < cap:
                changed = labels.copy()
                changed[a] = group
                yield (0, a, group), changed
    for a in range(len(labels)):
        for b in range(a + 1, len(labels)):
            if labels[a] != labels[b]:
                changed = labels.copy()
                changed[a], changed[b] = changed[b], changed[a]
                yield (1, a, b), changed


def trace(original, routed, layout, cap):
    physical_tokens = [None] * routed.num_qubits
    for logical, physical in enumerate(layout):
        physical_tokens[physical] = logical
    last = {}
    predecessors = {}
    expected = {}
    for i, instruction in enumerate(original.data):
        op, wires, classical = instruction
        if op.name == "barrier":
            continue
        ids = tuple(original.find_bit(w).index for w in wires)
        predecessors[i] = {last[q] for q in ids if q in last}
        expected[i] = (op.name, ids, tuple(original.find_bit(c).index for c in classical), [float(p) for p in op.params])
        for q in ids:
            last[q] = i
    done = set()
    actual_counts = Counter()
    for op, wires, classical in routed.data:
        actual_counts[op.name] += 1
        if op.name == "barrier":
            continue
        positions = tuple(routed.find_bit(w).index for w in wires)
        if op.name == "swap":
            a, b = positions
            assert a // cap != b // cap
            physical_tokens[a], physical_tokens[b] = physical_tokens[b], physical_tokens[a]
            continue
        ids = tuple(physical_tokens[w] for w in positions)
        assert None not in ids
        if len(positions) == 2 and op.name != "barrier":
            assert positions[0] // cap != positions[1] // cap
        signature = (op.name, ids, tuple(routed.find_bit(c).index for c in classical))
        candidates = [i for i, e in expected.items() if i not in done and predecessors[i] <= done and e[:3] == signature]
        assert candidates, ("Unexpected logical operation", signature)
        chosen = min(candidates)
        parameters = expected[chosen][3]
        assert len(parameters) == len(op.params)
        assert all(math.isclose(a, float(b), abs_tol=1e-12, rel_tol=0) for a, b in zip(parameters, op.params))
        done.add(chosen)
    assert len(done) == len(expected)
    return actual_counts


def main(directory):
    cases = json.loads((directory / "cases.json").read_text())
    cohort = json.loads((ROOT / "COHORT.json").read_text())["circuits"]
    assert len(cases) == 2 * len(cohort)
    assert len({case["id"] for case in cases}) == len(cases)
    reductions = {"tight": [], "loose": []}
    counts = {"tight": Counter(), "loose": Counter()}
    routings = 0
    feasible_total = 0
    for number, item in enumerate(cohort):
        for regime in ["tight", "loose"]:
            case = next(c for c in cases if c["id"] == f"{number:03d}-{regime}")
            assert case["benchmark"] == item["path"] and case["sha256"] == item["sha256"]
            n, cap = case["qubits"], case["capacity"]
            assert n == item["qubits"] and cap == (math.ceil(n / 3) if regime == "tight" else n)
            path = directory / "circuits" / f"{case['id']}-input.qasm.gz"
            original = QuantumCircuit.from_qasm_str(gzip.decompress(path.read_bytes()).decode())
            two = QuantumCircuit(n)
            for op, wires, _ in original.data:
                if op.num_qubits == 2:
                    two.append(op, [original.find_bit(w).index for w in wires])
            layers = [layer["partition"] for layer in circuit_to_dag(two).layers()]
            assert len(layers) == len(case["layers"])
            weights = Counter()
            factor = Fraction(1)
            for index, layer in enumerate(layers):
                pairs = []
                for pair in layer:
                    a, b = [two.find_bit(q).index for q in pair]
                    pairs.append([a, b])
                    weights[tuple(sorted((a, b)))] += factor
                assert pairs == case["layers"][index]
                factor *= Fraction(9, 10)
            scale = int(case["denominator"])
            assert scale == 10**(len(layers) - 1)
            integer = {pair: int(value * scale) for pair, value in weights.items()}
            assert all(value * scale == integer[pair] for pair, value in weights.items())
            assert integer == {(a, b): int(w) for a, b, w in case["edges"]}
            total = sum(integer.values())
            best = None
            lex = None
            ties = 0
            feasible = 0
            for labels in enumerate_feasible(n, cap):
                cost = intra(labels, integer)
                feasible += 1
                if best is None or cost < best:
                    best, lex, ties = cost, list(labels), 1
                elif cost == best:
                    ties += 1
            feasible_total += feasible
            assert case["optimum"] == {"numerator": str(total - best), "feasible": feasible, "ties": ties}
            assert case["arms"]["cut_optimum"]["partition"] == lex
            seeds = case["greedy_seeds"]
            assert [row["seed"] for row in seeds] == list(range(16))
            for row in seeds:
                assert int(row["cut_numerator"]) == total - intra(row["partition"], integer)
                assert row["partition"] == [slot // cap for slot in row["literal_layout"]]
            winning = min(seeds, key=lambda row: (-int(row["cut_numerator"]), row["seed"]))
            assert winning["seed"] == case["best_seed"]
            assert winning["partition"] == case["arms"]["best16"]["partition"]
            current = seeds[0]["partition"].copy()
            for step in case["exchange_steps"]:
                before = intra(current, integer)
                options = [(before - intra(labels, integer), operation, labels) for operation, labels in neighbors(current, cap)]
                options = [row for row in options if row[0] > 0]
                gain, operation, current = min(options, key=lambda row: (-row[0], row[1]))
                assert list(operation) == step["operation"] and int(step["gain"]) == gain
                assert int(step["before"]) == total - before and int(step["after"]) == total - intra(current, integer)
            assert current == case["arms"]["exchange"]["partition"]
            assert all(intra(labels, integer) >= intra(current, integer) for _, labels in neighbors(current, cap))
            for name, arm in case["arms"].items():
                partition, layout = arm["partition"], arm["layout"]
                assert len(partition) == n and all(partition.count(g) <= cap for g in range(3))
                assert int(arm["cut_numerator"]) == total - intra(partition, integer)
                assert len(set(layout)) == n and all(0 <= p < 3 * cap for p in layout)
                assert partition == [p // cap for p in layout]
                if name != "literal_seed0":
                    for group in range(3):
                        members = [v for v in range(n) if partition[v] == group]
                        assert [layout[v] for v in members] == list(range(group * cap, group * cap + len(members)))
                packed = (directory / "circuits" / f"{case['id']}-{name}.qasm.gz").read_bytes()
                assert hashlib.sha256(packed).hexdigest() == arm["routed_qasm_sha256"]
                routed = QuantumCircuit.from_qasm_str(gzip.decompress(packed).decode())
                operations = trace(original, routed, layout, cap)
                assert dict(operations) == arm["operations"]
                assert operations["cz"] + 3 * operations["swap"] == arm["cz_equivalent"]
                assert routed.depth() == arm["depth"]
                routings += 1
            base = case["arms"]["canonical_seed0"]["cz_equivalent"]
            value = case["arms"]["exchange"]["cz_equivalent"]
            assert base > 0 or value == 0
            reductions[regime].append(Fraction(base - value, base) if base else Fraction(0))
            counts[regime]["improved" if value < base else "regressed" if value > base else "tied"] += 1
    summary = {regime: {"circuits": len(values), "mean_fractional_cz_equivalent_reduction": float(sum(values) / len(values)),
                        "exact_mean": str(sum(values) / len(values)), "counts": dict(counts[regime])} for regime, values in reductions.items()}
    result = {"state": "passed", "cases": len(cases), "saved_routings_independently_checked": routings,
              "feasible_partitions_independently_enumerated": feasible_total, "summary": summary,
              "scope": "Finite partition and abstract symbolic SWAP-routing audit. Not full Atomique or physical fidelity."}
    (directory / "independent-validation.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(ROOT / sys.argv[1])
