"""Versioned Blood kernel boundary; reference fallback only when not configured."""
import ctypes
import json
import os
import subprocess
from pathlib import Path


class NativeError(RuntimeError):
    pass


def request(operation, **fields):
    return dict(operation=operation, budget=0, overhead=0, entries=[], terms=[],
                texts=[], edges=[], seeds=[], node_count=0, depth=0) | fields


def _response(ids=(), scores=(), used=0, error=""):
    return {"ok": not error, "error": error, "ids": list(ids), "scores": list(scores), "used": used}


def reference(req):
    operation = req["operation"]
    if operation == "plan":
        used, budget = req["overhead"], req["budget"]
        entries = req["entries"]
        if len(entries) > 20000 or used > budget:
            return _response(error="invalid budget or candidate count")
        ids, groups, seen = [], set(), set()
        for item in entries:
            if item["id"] in seen:
                return _response(error="duplicate candidate id")
            seen.add(item["id"])
            if item["required"]:
                if item["cost"] > budget - used:
                    return _response(error="required instructions exceed budget")
                ids.append(item["id"])
                used += item["cost"]
        for item in entries:
            if not item["required"] and (not item["group"] or item["group"] not in groups):
                if item["cost"] <= budget - used:
                    ids.append(item["id"])
                    used += item["cost"]
                    if item["group"]:
                        groups.add(item["group"])
        return _response(ids=ids, used=used)
    if operation == "score":
        if len(req["terms"]) > 32 or len(req["texts"]) > 20000:
            return _response(error="score input too large")
        return _response(scores=[sum(bool(t) and t in body for t in req["terms"])
                                 for body in req["texts"]])
    if operation == "expand":
        n, edges, seeds, depth = (req[k] for k in ("node_count", "edges", "seeds", "depth"))
        if n > 20000 or len(edges) > 100000 or depth > 4:
            return _response(error="graph input too large")
        if any(e["source"] >= n or e["target"] >= n for e in edges):
            return _response(error="invalid graph edge")
        if any(seed >= n for seed in seeds):
            return _response(error="invalid seed")
        ids = list(dict.fromkeys(seeds))
        seen, current = set(ids), set(ids)
        for _ in range(depth):
            following = []
            for edge in edges:
                if edge["source"] in current and edge["target"] not in seen:
                    following.append(edge["target"])
                    seen.add(edge["target"])
            ids.extend(following)
            current = set(following)
            if not current:
                break
        return _response(ids=ids)
    return _response(error="unknown operation")


class Backend:
    """Explicit operator-selected local executable or shared library."""
    def __init__(self, executable=None, library=None):
        self.executable = executable or os.getenv("CONTEXTFORGE_NATIVE")
        self.library = library or os.getenv("CONTEXTFORGE_NATIVE_LIBRARY")
        if self.executable and self.library:
            raise NativeError("Choose one Blood backend, not both.")
        self._lib = None
        if self.library:
            try:
                self._lib = ctypes.CDLL(str(Path(self.library).expanduser().resolve(strict=True)))
                version = self._lib.contextforge_abi_version
                version.restype = ctypes.c_uint32
                version.argtypes = []
                if version() != 1:
                    raise NativeError("Blood library ABI version mismatch.")
                fn = self._lib.contextforge_process_json
                fn.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
                fn.restype = ctypes.c_int64
            except (OSError, AttributeError) as exc:
                raise NativeError("Cannot load configured Blood library.") from exc

    @property
    def name(self):
        return "blood-library" if self.library else "blood-process" if self.executable else "reference"

    def call(self, req):
        if self.name == "reference":
            result = reference(req)
        else:
            payload = json.dumps(req, ensure_ascii=True, separators=(",", ":")).encode()
            if len(payload) > 16 * 1024 * 1024:
                raise NativeError("Native request exceeds 16 MiB.")
            try:
                if self._lib:
                    out = ctypes.create_string_buffer(2 * 1024 * 1024)
                    n = self._lib.contextforge_process_json(payload, len(payload), out, len(out))
                    if n < 0 or n > len(out):
                        raise NativeError(f"Blood ABI rejected request (status {n}).")
                    result = json.loads(out.raw[:n])
                else:
                    exe = Path(self.executable).expanduser()
                    if not exe.is_absolute():
                        raise NativeError("Configured Blood executable must be an absolute path.")
                    proc = subprocess.run([str(exe)], input=payload, capture_output=True,
                                          timeout=30, check=True)
                    if len(proc.stdout) > 2 * 1024 * 1024:
                        raise NativeError("Native response exceeds limit.")
                    result = json.loads(proc.stdout)
            except (OSError, subprocess.SubprocessError, ValueError) as exc:
                raise NativeError("Configured Blood kernel failed; no silent fallback.") from exc
        if (not isinstance(result, dict) or type(result.get("ok")) is not bool
                or not isinstance(result.get("error"), str)
                or type(result.get("used")) is not int or result["used"] < 0
                or any(not isinstance(result.get(key), list) or
                       any(type(x) is not int or x < 0 for x in result[key])
                       for key in ("ids", "scores"))):
            raise NativeError("Invalid kernel response.")
        return result

    def score(self, texts, terms):
        if not terms:
            return [0] * len(texts)
        result = []
        for start in range(0, len(texts), 128):
            batch = texts[start:start+128]
            response = self.call(request("score", texts=batch, terms=terms))
            if (not response["ok"] or len(response["scores"]) != len(batch)
                    or any(n > len(terms) for n in response["scores"])):
                raise NativeError("Invalid kernel scores.")
            result.extend(response["scores"])
        return result

    def plan(self, entries, budget, overhead):
        response = self.call(request("plan", entries=entries, budget=budget, overhead=overhead))
        if not response["ok"]:
            raise NativeError(response["error"])
        by_id = {e["id"]: e for e in entries}
        ids = response["ids"]
        if len(ids) != len(set(ids)) or any(i not in by_id for i in ids):
            raise NativeError("Invalid kernel selection.")
        required = [e["id"] for e in entries if e["required"]]
        groups = [by_id[i]["group"] for i in ids if not by_id[i]["required"] and by_id[i]["group"]]
        used = overhead + sum(by_id[i]["cost"] for i in ids)
        if (ids[:len(required)] != required or len(groups) != len(set(groups))
                or used > budget or used != response["used"]):
            raise NativeError("Kernel violated selection constraints.")
        return ids

    def expand(self, paths, edges, seeds, depth):
        if not seeds or not depth:
            return list(seeds)
        ids = {p: i for i, p in enumerate(paths)}
        response = self.call(request("expand", node_count=len(paths), depth=depth,
                                     seeds=[ids[p] for p in seeds],
                                     edges=[{"source": ids[a], "target": ids[b]} for a, b in edges]))
        result = response["ids"]
        if (not response["ok"] or len(result) != len(set(result))
                or any(i >= len(paths) for i in result)
                or result[:len(seeds)] != [ids[p] for p in seeds]):
            raise NativeError("Invalid graph expansion.")
        return [paths[i] for i in result]
