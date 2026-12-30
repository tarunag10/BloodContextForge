"""Reproducible kernel comparison and labelled synthetic retrieval evaluation."""
import argparse
import json
import os
import statistics
import subprocess
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
from contextforge import Engine
from contextforge.native import Backend, request, reference


def measure(fn, runs=10):
    times=[]
    for _ in range(runs):
        start=time.perf_counter_ns(); fn()
        times.append((time.perf_counter_ns()-start)/1e6)
    return {"p50_ms":round(statistics.median(times),4),
            "p95_ms":round(sorted(times)[max(0,(95*len(times)+99)//100-1)],4)}


def run(executable=None, library=None, n=1000):
    req=request("plan",budget=12000,overhead=120,
                entries=[dict(id=i,cost=25+i%500,group=i%130,required=i<2) for i in range(n)])
    with patch.dict(os.environ,{"CONTEXTFORGE_NATIVE":"","CONTEXTFORGE_NATIVE_LIBRARY":""}):
        backends=[Backend()]
        if executable: backends.append(Backend(executable=executable))
        if library: backends.append(Backend(library=library))
        result={}
        for backend in backends:
            assert backend.call(req)==reference(req)
            result[backend.name]={"plan":measure(lambda:backend.call(req),30)}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            subprocess.run(["git","init","-q",tmp],check=True)
            for i in range(200):
                (root/f"noise_{i}.py").write_text(f"def paint_{i}():\n    return {i}\n"*20)
            (root/"auth.py").write_text("from sessions import Session\ndef authenticate():\n    return Session()\n")
            (root/"sessions.py").write_text("class Session:\n    pass\n")
            (root/"AGENTS.md").write_text("Keep relevant context and provenance.\n")
            total=sum(p.stat().st_size for p in root.glob("*.py"))
            for backend in backends:
                engine=Engine(root,backend)
                engine.index()
                pack=engine.pack("authenticate",3000)
                assert {"auth.py","sessions.py","AGENTS.md"}<=set(pack["included"])
                result[backend.name]["pack_with_refresh"]=measure(lambda:engine.pack("authenticate",3000))
                result[backend.name]["fixture_recall"]=1.0
                result[backend.name]["pack_bytes"]=len(pack["text"].encode())
                result[backend.name]["source_corpus_bytes"]=total
        return result


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--executable")
    p.add_argument("--library")
    p.add_argument("--candidates",type=int,default=1000)
    a=p.parse_args()
    if not 1<=a.candidates<=20000:p.error("candidates must be 1..20000")
    print(json.dumps(run(a.executable,a.library,a.candidates),indent=2))
