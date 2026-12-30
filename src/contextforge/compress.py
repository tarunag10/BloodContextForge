"""Loss-aware run-length reduction; no semantic rewriting."""
import re

IMPORTANT = re.compile(r"error|warn|fail|exception|traceback|fatal|panic|denied|"
                       r"secret|token|password|must|never|assert", re.I)


def compress_output(text: str) -> dict:
    lines = text.splitlines(keepends=True)
    out, removed = [], 0
    i = 0
    while i < len(lines):
        j = i + 1
        while j < len(lines) and lines[j] == lines[i]:
            j += 1
        count = j - i
        if count > 1 and not IMPORTANT.search(lines[i]):
            out.append(lines[i])
            marker = f"[contextforge: {count - 1} identical consecutive lines omitted]\n"
            if not lines[i].endswith(("\n", "\r")):
                out.append("\n")
            out.append(marker)
            removed += count - 1
        else:
            out.extend(lines[i:j])
        i = j
    result = "".join(out)
    if len(result.encode()) >= len(text.encode()):
        result, removed = text, 0
    return {"text": result, "omitted_lines": removed,
            "input_bytes": len(text.encode()), "output_bytes": len(result.encode())}
