"""Count records per source, label and scam type in data/interim/.

Run from the repo root:  python -m ml.src.stats
"""
from collections import Counter
from pathlib import Path

from .io_utils import read_jsonl

if __name__ == "__main__":
    total = Counter()
    for path in sorted(Path("data/interim").glob("*.jsonl")):
        if path.name == "links.jsonl":
            links = read_jsonl(path)
            print(f"{path.name}: {Counter(l['label'] for l in links)}")
            continue
        recs = read_jsonl(path)
        print(f"{path.name}: {len(recs)} records")
        total.update((r["label"], r["scam_type"], r["origin"]) for r in recs)
    print("\nlabel      scam_type      origin      count")
    for (label, stype, origin), n in sorted(total.items()):
        print(f"{label:10} {stype:14} {origin:10} {n:6}")
