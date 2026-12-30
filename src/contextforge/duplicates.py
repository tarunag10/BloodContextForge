"""Bounded near-duplicate reporting; never discard information on similarity alone."""
import re
from collections import defaultdict

def report(rows, threshold=0.8, max_files=500):
    if not 0.5 <= threshold <= 1 or not 1 <= max_files <= 1000:
        raise ValueError("Invalid duplicate threshold or file limit.")
    groups = defaultdict(list)
    sample = sorted(rows, key=lambda r:r["path"])
    for row in sample:
        groups[row["digest"]].append(row["path"])
    exact = [paths for paths in groups.values() if len(paths)>1]
    signatures = []
    for row in sample[:max_files]:
        terms = re.findall(r"\w+|[^\w\s]", row["content"])[:4000]
        shingles = set(zip(terms, terms[1:], terms[2:]))
        if len(shingles) >= 5:
            signatures.append((row, shingles))
    near = []
    for i,(a,sa) in enumerate(signatures):
        for b,sb in signatures[i+1:]:
            if a["digest"]==b["digest"]:
                continue
            if min(len(sa),len(sb))/max(len(sa),len(sb)) < threshold:
                continue
            similarity=len(sa & sb)/len(sa | sb)
            if similarity>=threshold:
                near.append({"a":a["path"],"b":b["path"],"similarity":round(similarity,4)})
                if len(near)>=1000:
                    return {"exact":exact,"near":near,"sampled":min(len(sample),max_files),"truncated":True}
    return {"exact":exact,"near":near,"sampled":min(len(sample),max_files),"truncated":len(sample)>max_files}
