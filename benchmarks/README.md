# Benchmarks
Run `PYTHONPATH=src python benchmarks/run.py --files 200` from the repository root. It creates and deletes a synthetic Git working tree, measures cold index, unchanged refresh, one-file refresh, search and pack (including refresh). It checks top-hit correctness. No network or private data.

For meaningful comparisons, report hardware, OS, Python/SQLite/Blood versions, corpus composition and exact command; control disk-cache state; repeat runs and record distributions. Include context retrieval recall and task completion, not just latency. This tiny synthetic workload does not establish a speedup against other tools.
