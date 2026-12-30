"""Synthetic microbenchmark; timings are machine-specific, not speedup claims."""
import argparse
import json
import statistics
import subprocess
import tempfile
import time
from pathlib import Path
from contextforge import Engine


def measure(fn, count=1):
    samples = []
    for _ in range(count):
        start = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - start) * 1000)
    return {"median_ms": round(statistics.median(samples), 3), "samples_ms": [round(x, 3) for x in samples]}


def run(count):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        subprocess.run(["git", "init", "-q", temp], check=True)
        for i in range(count):
            (root / f"module_{i}.py").write_text(f"def function_{i}():\n    return {i}\n")
        (root / "AGENTS.md").write_text("Keep source provenance.\n")
        engine = Engine(root)
        cold = measure(engine.index)
        warm = measure(engine.index, 5)
        (root / "module_0.py").write_text("def authentication_flow():\n    return True\n")
        delta = measure(engine.index)
        search = measure(lambda: engine.search("authentication_flow"), 10)
        pack = measure(lambda: engine.pack("authentication_flow"), 5)
        hit = engine.search("authentication_flow")[0]["path"]
        assert hit == "module_0.py"
        return {"synthetic_files": count + 1, "cold_index": cold, "warm_refresh": warm,
                "one_change_refresh": delta, "search": search, "pack_with_refresh": pack,
                "top_hit_check": hit}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--files", type=int, default=200)
    args = p.parse_args()
    if not 1 <= args.files <= 100000:
        p.error("--files must be 1..100000")
    print(json.dumps(run(args.files), indent=2))
