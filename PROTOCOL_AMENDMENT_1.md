# Before first completed case: Qiskit coupling-map argument

First execution at f5b2bbc stopped with KeyError coupling_map in Terra0.23.3 argument normalization before any completed/routed case. first-execution/execution-status.json and first-execution.log retain the failure; partial-cases.json is empty. Source baseline and finite objective computation had run for the first input, but no outcome was inspected or selected.

Pass the exact same complete multipartite edge list through the documented CouplingMap class, rather than a raw list of tuples. No cohort, physical edge, objective, seed, comparator, exchange rule, metric or checker is changed. This is an API representation fix. The first attempt is not overwritten; amended attempt goes in amended-execution. Original PRE_EXECUTION_FREEZE remains intact; AMENDED_FREEZE binds the one-line runner repair before any amended outcomes.

NumPy det warnings were emitted during input transpilation, as in the smoke check; they remain in the first log. Their cause is not established. Semantic auditing remains mandatory.
