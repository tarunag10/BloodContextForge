# Benchmarks
Run `PYTHONPATH=src python benchmarks/run.py --files 200` from the repository root. It creates and deletes a synthetic Git working tree, measures cold index, unchanged refresh, one-file refresh, search and pack (including refresh). It checks top-hit correctness. No network or private data.

For meaningful comparisons, report hardware, OS, Python/SQLite/Blood versions, corpus composition and exact command; control disk-cache state; repeat runs and record distributions. Include context retrieval recall and task completion, not just latency. This tiny synthetic workload does not establish a speedup against other tools.

Compare all configured kernels (including subprocess overhead) with a labelled retrieval fixture:

```sh
PYTHONPATH=src python benchmarks/compare.py --executable "$PWD/native/blood/build/contextforge-native" --library "$PWD/native/blood/build/libcontextforge.so"
```

The fixture checks auth and its dependency plus mandatory instructions. Corpus size excludes the instruction file; pack bytes include the evidence envelope. No claim about real-world recall, model success or native acceleration is inferred from this small fixture.
