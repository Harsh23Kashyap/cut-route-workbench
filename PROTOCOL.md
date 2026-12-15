# Prospective study: array partitions versus routing work

Freeze before implementation or benchmark outcomes. Source: Wang et al., Atomique, ISCA2024/arXiv2311.15123v3. Author archive Zenodo10995324, MD5 f7d1a7230b9a178ce4e735d715a06967. Entire17-page text/appendix/references and displayed Figures1–25 reviewed. Appendix mentions outputs through26, but inspected paper captions stop at25; do not invent a figure. Selected FPQAC compiler472lines/coupling70lines read fully; generic_utils1–155 only. Full source router/fidelity model not being reproduced.

## Question and scope

Does a capacity-preserving local improvement of the source's discounted cross-array objective also reduce abstract SWAP routing work? This extends the array-mapping component with a practical review/certificate and measures a downstream quantity rather than equating a better cut with compiler improvement. Local exchange and exhaustive partitioning are established techniques, not claimed novel algorithms. No neutral-atom hardware, physical movement validity, fidelity, full Atomique results or advising-availability claim.

## Cohort and environment

COHORT.json fixes all archive benchmark QASM files with exactly one qreg and3–9 declared qubits, deduplicated by exact content SHA256 before scoring, path-sorted representative. All included; no outcome-based selection. Parse/transpile failure retained and reported by path; no silent replacement or denominator changes. Protocol-wide failures stop with complete first failure receipt before any amendment.

Python3.9.25, NumPy1.23.5, QiskitTerra0.23.3 compatibility environment. Original Terra0.21.2 dependency install failed on tweedledum1.1.1 metadata before scientific execution, retained in sources/environment-attempts.json. Newer Terra is a substantive qualification, not exact source environment. CPU only, serial native numerical threads; Mert retains MPS. Package versions frozen in requirements-lock.txt before execution.

## Inputs, objective and source baseline

Initial QASM optimization once per circuit: transpile basis[cz,id,u2,u1,u3], optimization_level3, seed_transpiler0, no coupling map. Literal author heuristic_partition method is extracted unchanged via Python AST and run with real QuantumCircuit/circuit_to_dag/NumPy; validate source hash. Do not execute the rest of the third-party module. Method filters2Q gates, builds the real Qiskit DAG, uses gamma0.9 per layer, seed0 and capacity-checking greedy assignment. Only selected method execution is claimed.

Independently reconstruct the discounted weighted graph from real DAG layers. For exact objective evaluation use integer weights scaled by10^(L−1): each gate in layer l contributes9^l*10^(L−1−l). Common denominator10^(L−1) cancels. Preserve source float tie decisions; do not rewrite them as exact arithmetic. Check float matrix agreement with explicit tolerance1e−10 absolute/1e−12relative. All partition costs evaluated using integer weights.

Two three-array capacities: tight[c,c,c] with c=ceil(n/3), and loose[n,n,n]. Each represented as1row×capacity columns. Complete bidirectional multipartite coupling graph. All input qubits must fit and every layout be injective/in bounds. No original asymmetric hardware settings claim.

## Arms, frozen controls

1. Literal source seed0 layout, including its within-array insertion order.
2. Canonical source seed0 partition: within each array place sorted logical IDs consecutively. This is the primary baseline and isolates array assignment from within-array placement.
3. Exchange: start from seed0 partition, repeatedly choose greatest exact positive cut gain among feasible single-vertex moves and two-vertex swaps across arrays; deterministic lexicographic operation tie-break. Stop at no positive gain. No tuning, restarts or routing feedback. Canonical slots as arm2.
4. Stronger greedy control: literal source seeds0..15, select largest exact cut, lowest seed on ties; canonical slots. Sixteen starts has more search budget; report it without claiming matched compute.
5. Exhaustive optimum of weighted cut over every feasible3^n array assignment; lexicographically first optimum. Canonical slots. This certifies the finite objective only, not optimal routing; do not select a cut tie using routing outcome.

Record every source seed, exchange path, feasible optimum count, baseline cut gap, all chosen partition/layout vectors. Within-array canonicalization is an explicit intervention; retain literal arm1 to expose its effect.

## Routing and invariant validation

For each of5layouts, route the same optimized input with real Qiskit transpile on the same coupling graph: optimization_level0, routing_method=sabre, seed_transpiler0, basis[cz,id,u2,u1,u3,swap]. SWAP gates stay explicit to independently audit semantics. Count CZ-equivalent routing cost CZ+3*SWAP, where standard SWAP decomposes to3CZ plus1Q gates; do not call it measured Atomique final CZ/fidelity. Report1Q count and depth as secondary, not atom-router time.

Independent token ledger starts from the supplied initial layout, swaps logical/ancilla tokens at every physical SWAP, checks each2Q operation uses a legal cross-array edge, and matches every remaining gate to the next original logical gate on all involved wires with name/parameter agreement. Permit reordering only of disjoint gates. Every original logical operation consumed exactly once; no unexplained ancillary gates. Check all layouts/capacities, source method agreement, exchange monotonicity/local optimality, every feasible assignment optimum and all integer summary arithmetic in a separate checker. Any failure retained; don't report semantic equivalence from mere transpiler success. This is a symbolic gate-trace audit, not full-state noise simulation.

## Registered outcomes and reporting

Primary: circuit-macro mean fractional CZ-equivalent reduction (canonical_seed0−exchange)/canonical_seed0 on tight capacity, zero-cost cases defined separately as0when bothzero; otherwise reject impossible positivecostatzerobase. Also report exact improve/tie/regress counts, paired absolute costs and per-family breakdown. Archive both capacity settings, literal-vs-canonical sensitivity, 16-start and optimum results even if they weaken the finding. Loose-capacity differences secondary. Full fixed-cohort descriptive study; no population significance/CI or general superiority claim. No cherry-picked routing seed, outcome-dependent cohort or rerun. Runtime observation descriptive only, no speed claim.

First terminal outputs/failures saved once, fresh run compared under same pinned environment; do not overwrite first outcomes. Native website should show whether cut gain translates to routing gain, source/extension boundaries, exact gap, deterministic contrasting cases, capacity/partition visualization, useful source-bound review export and concise caveats. Free-form application edits are separate calculations, never added to frozen cohort/results.
