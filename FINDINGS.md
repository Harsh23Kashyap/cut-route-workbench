# Better partitions, mixed routing outcomes

I tested a local exchange step on Atomique's array-partition objective, then checked whether it reduced a separate abstract routing cost. The fixed cohort contains 70 circuits from the author-linked artifact, with 3–9 qubits each. Two capacity settings and five layouts give 140 cases and 700 saved routings.

The independent checker validates every saved quantum/measurement gate trace and enumerates 100,416 feasible partitions. This is a component extension in a compatibility environment. It does not reproduce the full Atomique compiler, physical atom movements or fidelity model.

## Registered primary comparison

Under tight capacity, local exchange reduces the circuit-macro mean fractional CZ-equivalent cost by **2.8911864%** against the source seed-0 partition with canonical within-array slots.

| Result | Circuits |
|---|---:|
| Lower routing cost | 19 |
| Equal cost | 47 |
| Higher cost | 4 |

The headline averages each circuit's fractional cost change. It is not a ratio of pooled gate counts. The cohort is small, weighted heavily toward five qubits and includes related benchmark families. This is a descriptive result for these circuits, not a population improvement estimate.

Exchange improves the weighted cut on 33 of the 70 tight-capacity circuits. A better cut does not establish a cheaper routed circuit: even the exhaustive cut optimum produces higher routing cost than the canonical source baseline on nine circuits.

## Stronger controls

The 16-start source-greedy control matches exchange's cut on 64 tight-capacity cases and beats it on six. Exchange never beats its best cut. Their search budgets differ, so no compute-matched superiority is claimed.

All entries below compare saved abstract routing cost with the canonical source seed-0 baseline.

| Tight-capacity layout | Lower cost | Equal | Higher cost | Mean fractional cost reduction |
|---|---:|---:|---:|---:|
| Literal source layout | 8 | 50 | 12 | −0.427954% |
| Local exchange | 19 | 47 | 4 | 2.891186% |
| Best of 16 greedy starts | 20 | 43 | 7 | 2.688742% |
| Exact cut optimum | 24 | 37 | 9 | 2.815931% |

Under loose capacity, exchange improves 27 cut scores. Its mean fractional routing-cost reduction is **0.4484713%**, with 14 improvements, 49 ties and seven regressions. The 16-start control again matches 64 cut scores and beats six.

| Loose-capacity layout | Lower cost | Equal | Higher cost | Mean fractional cost reduction |
|---|---:|---:|---:|---:|
| Literal source layout | 7 | 44 | 19 | −1.462649% |
| Local exchange | 14 | 49 | 7 | 0.448471% |
| Best of 16 greedy starts | 12 | 45 | 13 | −0.123835% |
| Exact cut optimum | 18 | 46 | 6 | 1.016793% |

These controls are part of the finding. The exact oracle certifies the finite partition objective, not routing cost. Within-array placement also matters, which is why the literal source layout remains separate from the canonical baseline.

## What ran

Before scoring, I selected every benchmark QASM file in the author-linked Zenodo 10995324 archive with one declared quantum register and 3–9 qubits. There are 70 files and 70 unique content hashes. The 45,625,305-byte archive matches its published MD5, `f7d1a7230b9a178ce4e735d715a06967`.

Each circuit receives one fixed real-Qiskit optimization. The unchanged author `heuristic_partition` method is extracted by AST and run with real QuantumCircuit, NumPy and DAG objects. Its source hash and all 16 source seeds are retained. The rest of the author module is not executed.

The layer decay is the source default, 0.9. Independent integer weights represent exact powers of 9/10, so objective evaluation and exhaustive certificates do not depend on floating-point score ties. The literal author method keeps its original floating-point assignment decisions.

Tight capacity uses three arrays with `ceil(n/3)` slots each; loose capacity uses three arrays with `n` slots each. Canonicalization sorts logical qubits within each array. The local extension takes the largest exact positive cut gain among feasible single-vertex moves and cross-array pair swaps, using fixed lexicographic ties. It stops at local optimality. It receives no routing feedback and does not tune its path after observing outcomes.

The exhaustive oracle considers every feasible assignment and retains the first lexicographic cut optimum. It does not choose among tied cuts using routing cost.

## Routing and independent validation

Real Qiskit SABRE routes each layout on the same complete multipartite coupling graph, using optimization level 0, seed 0 and explicit SWAP gates. Cost is **CZ + 3 × SWAP**, the standard abstract decomposition count. One-qubit operation counts and depth are secondary; depth includes actual barrier directives. These are not measured physical atom-router times or fidelity estimates.

A separately implemented validator replays all 700 saved QASM traces. It tracks logical tokens through physical SWAPs, checks legal cross-array edges and consumes every non-barrier logical operation and measurement, including classical destinations. It also independently reconstructs exact weights, enumerates feasible partitions, verifies exchange steps and local optimality, checks every selected layout and recomputes summary fractions.

Barrier directives are excluded from the symbolic gate-trace proof. Directive scheduling, noise and physical execution equivalence are not established. The audit is not a full-state physical simulation.

## Environment and retained failures

The study uses Python 3.9.25, NumPy 1.23.5 and Qiskit Terra 0.23.3. Installation of the artifact's older Terra 0.21.2 stack failed on tweedledum 1.1.1 metadata before experiments. This compatibility environment is not the exact author environment.

NumPy determinant divide/invalid warnings occurred during input transpilation and remain in the logs. Their cause is unestablished. Passing the symbolic trace checks does not explain those warnings or prove a physical noise model.

The internal protocol commit `3a55e21` preceded the runner/checker commit `f5b2bbc` and experimental outcomes. This is local prospective chronology, not an external preregistration.

The first attempt stopped before a completed case on coupling-map argument normalization. Amendment `0f10771` changed only the API representation to `CouplingMap`. That attempt then stopped after 112 complete cases when Terra inserted a measurement barrier absent from the original gate list. Amendment `b8d4a05` prospectively stated the barrier exclusion for both validators, before any comparative results were analyzed.

The complete amended run exactly reproduces all 112 previous case records and their saved QASM hashes. Both failures remain preserved. First complete outcomes and validation were committed at `dc43f94`.

A fresh local run reproduces all 140 case records and all 700 routed-circuit hashes in the same pinned compatibility stack, and passes independent validation again. Cross-platform equality is not established. The separate prospective remote check records differences without replacing first outcomes.

The first Linux CI execution independently validates all 700 fresh routings and reproduces all 140 exact weighted graphs, all 700 selected-arm partitions, all 700 routing costs and both aggregate summaries. Only 160 of 700 routed-QASM hashes and 32 of 140 complete case records match the saved macOS execution. The cause of those body/record differences is not established. This is cost and finite-objective agreement, not circuit-byte or full-record portability. `PORTABILITY.json` binds the receipt to run 49448689201 and its actual research artifact 16837407209.

## Practical use

The browser workbench compares the saved source, exchange, 16-start and exact-cut layouts. It lets a reader change a draft partition, check exact cut weight and capacity, and export a source-bound review. It does not run Qiskit in the browser or invent routing costs for draft edits.

The useful next experiment is to test whether a partition objective can predict downstream routing across larger circuits, multiple routing seeds and the full physical router. The current study does not establish that result.

## Sources and reading coverage

Wang et al., *Atomique: A Quantum Compiler for Reconfigurable Neutral Atom Arrays*, ISCA 2024. [Paper revision](https://arxiv.org/abs/2311.15123), [author project](https://www.hanruiwang.com/projects/atomique), [artifact](https://doi.org/10.5281/zenodo.10995324).

The 17-page paper, references, appendix and displayed Figures 1–25 were reviewed. Its appendix mentions outputs through Figure 26, while the inspected captions stop at 25. The selected 472-line compiler and 70-line coupling source were read fully; only lines 1–155 of `generic_utils.py` were read, and its remaining 1,349 lines were not executed. No full-source reading claim is made.

The April 2024 artifact version is not assumed to match the November 2024 paper revision. Other compilers and benchmarks have separate provenance. Raw author archives, source, PDF, benchmark QASM, private intake and browser notes are excluded from the curated public snapshot.

