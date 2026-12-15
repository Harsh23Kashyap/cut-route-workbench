# Cut / Route

Does a better array partition reduce routing work? This companion to Wang et al.'s **Atomique** tests that connection on 70 small circuits from the author-linked artifact.

The local exchange step lowers mean abstract routing cost by **2.89%** under tight capacity: 19 circuits improve, 47 tie and 4 regress. A stronger 16-start greedy control matches or beats its cut score on every case. The practical result is a review tool that shows where the surrogate helps and where it misleads.

[Open the review bench](https://harsh23kashyap.github.io/cut-route-workbench/) · [Read the findings](FINDINGS.md)

## What is included

- The complete fixed cohort: 70 circuits, two capacity settings, five layouts each.
- The unchanged selected author partition method, acquired by checksum at reproduction time and run with real Qiskit objects.
- Capacity-preserving local exchange and an exhaustive small-instance cut certificate.
- Saved routing costs and an independent symbolic audit of all 700 routed circuits.
- A browser workbench with exact draft cut/capacity checks and review exports. Draft routing cost is explicitly untested.

The first completed study and its 112-case stopped predecessor are preserved locally. Published saved statistics and projection hashes do not require the raw author archive. The reproduction command obtains that archive from its authoritative record, verifies it and produces its own auditable traces locally.

## Scope

This is an array-mapping component study in a compatibility environment. It does not reproduce Atomique's full compiler, physical atom movements, fidelity model or paper benchmark results. The measured cost is **CZ + 3 × SWAP** on a complete multipartite coupling graph. Canonical within-array slots isolate the partition comparison; a separate literal-layout control exposes ordering sensitivity.

A cut optimum does not imply a routing optimum. Read [FINDINGS.md](FINDINGS.md) for all controls, cohort limitations, numerical warnings, first failures and the barrier-directive exclusion in the gate-trace proof.

## Run the checks

Use Python 3.9 and Node 24. The numerical environment is pinned in `requirements-lock.txt`.

```sh
python3.9 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python verify_release.py
node check_browser_math.mjs
```

To acquire the original artifact and run a fresh, independently checked cohort:

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python reproduce.py
```

`fresh-run` must not already exist. A fresh local execution reproduced all 140 case records and 700 routed-circuit hashes. Different platforms may change compilation choices; the fresh receipt records every comparison without rewriting the first outcomes. [CROSS_PLATFORM_CHECK.md](CROSS_PLATFORM_CHECK.md) states the comparison policy fixed before the first remote execution.

To serve the application:

```sh
python3 -m http.server 4666 --directory site
```

The public manifest seals the published scientific files. A separate private seal preserves all 855 original scientific files, including local routed QASM. Raw author PDFs, archive, compiler source, benchmark QASM, private intake and browser notes are excluded from the public snapshot.

## Source and chronology

Wang et al., *Atomique: A Quantum Compiler for Reconfigurable Neutral Atom Arrays*, ISCA 2024. [Paper revision](https://arxiv.org/abs/2311.15123), [author project](https://www.hanruiwang.com/projects/atomique), [artifact](https://doi.org/10.5281/zenodo.10995324).

`PROTOCOL.md` was committed internally before the runner and outcomes. Those internal commits are evidence of local chronology, not an external preregistration. The two protocol amendments retain the initial API failure and inserted-barrier audit failure. No outcome-dependent cohort or routing-seed selection was used. The artifact's April 2024 version is not assumed to match the November 2024 paper revision.

The author-linked record declares MIT licensing. Author code and third-party benchmark sources remain at their original source; consult their notices before reuse. Locally hosted fonts retain their required OFL notices. This project makes no claim about current advising or recruitment availability.
