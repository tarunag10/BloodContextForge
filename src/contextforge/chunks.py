"""Evidence-bearing source chunks, prioritising exact query hits and declarations."""
import hashlib
import json


def block(row, kind, text=None, start=None, end=None):
    data = {"path": row["path"], "kind": kind, "sha256": row["digest"],
            "text": row["content"] if text is None else text}
    if start is not None:
        data.update(start_line=start, end_line=end,
                    chunk_sha256=hashlib.sha256(text.encode()).hexdigest())
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"


def windows(row, terms, backend, width=30, limit=6):
    lines = row["content"].splitlines(keepends=True)
    if not lines:
        return []
    # Avoid passing individual extremely long lines to a bounded kernel.
    scores = backend.score([line[:4096].casefold() for line in lines], terms)
    spans = []
    symbols = json.loads(row["symbols"])
    for i in sorted(range(len(lines)), key=lambda i: (-scores[i], i)):
        if terms and scores[i] == 0 and spans:
            break
        if any(a <= i < b for a, b in spans):
            continue
        a, b = max(0, i - width // 2), min(len(lines), i + width // 2 + 1)
        # Prefer a short enclosing declaration when one is known.
        for sym in symbols:
            start, end = sym.get("line"), sym.get("end_line")
            if start and end and start - 1 <= i < end and end - start + 1 <= width:
                a, b = start - 1, min(len(lines), end)
                break
        if any(a < old_b and old_a < b for old_a, old_b in spans):
            continue
        spans.append((a, b))
        if len(spans) == limit or not terms:
            break
    return [(a + 1, b, "".join(lines[a:b])) for a, b in spans]
