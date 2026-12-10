"""Merge all data, propose an eval set for you to review, then freeze it and build train/val.

Step A (propose):  python -m ml.src.build_splits propose
    -> eval/eval_candidates.csv and eval/eval_links_candidates.csv for you to check by hand
Step B (freeze):   python -m ml.src.build_splits freeze
    -> eval/eval_set.jsonl, eval/eval_links.jsonl, eval/FROZEN.txt (fingerprint)
    -> data/processed/train.jsonl, val.jsonl, links_train.jsonl
Use --eval-synth-source to name the generator file used ONLY for eval (a different model).
"""
import argparse
import hashlib
import random
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz, process

from .io_utils import read_jsonl, write_jsonl
from .schema import validate
from .textutils import norm_key

INTERIM = Path("data/interim")
EVAL_DIR = Path("eval")
PROCESSED = Path("data/processed")

# Slice name -> (label, scam_type, how many items in the final eval set)
TEXT_QUOTAS = {
    "bank_kyc": ("scam", "bank_kyc", 60),
    "electricity": ("scam", "electricity", 50),
    "customer_care": ("scam", "customer_care", 50),
    "investment": ("scam", "investment", 50),
    "job": ("scam", "job", 50),
    "legit": ("legit", "none", 140),
}
LINK_QUOTAS = {"phishing": 30, "legit": 30}
NEVER_IN_EVAL = {"uci"}  # not Indian scams
SOURCE_RANK = {"manual": 0, "hf_scamshield_in": 1}  # lower = preferred; everything else after
EXTRA = 1.3  # propose 30% more than needed so you can reject bad ones


def load_text_records(exclude_files=("links.jsonl",)):
    recs = []
    for path in sorted(INTERIM.glob("*.jsonl")):
        if path.name in exclude_files:
            continue
        recs += read_jsonl(path)
    return recs


def dedupe(recs):
    """Keep one record per fingerprint, preferring real over synthetic and manual over others."""
    def rank(r):
        return (r["origin"] != "real", SOURCE_RANK.get(r["source"].split(":")[0], 9))
    best = {}
    for r in sorted(recs, key=rank):
        best.setdefault(norm_key(r["text"]), r)
    return list(best.values())


def pick_balanced(pool, n, seed=42):
    """Pick n items, rotating through languages so en / hi / hinglish are mixed."""
    rnd = random.Random(seed)
    by_lang = defaultdict(list)
    for r in pool:
        by_lang[r["lang"]].append(r)
    for lst in by_lang.values():
        rnd.shuffle(lst)
        lst.sort(key=lambda r: (r["origin"] != "real", SOURCE_RANK.get(r["source"].split(":")[0], 9)))
    out, langs = [], ["hinglish", "hi", "en"]
    while len(out) < n and any(by_lang[l] for l in langs):
        for l in langs:
            if by_lang[l] and len(out) < n:
                out.append(by_lang[l].pop(0))
    return out


def propose(args):
    recs = dedupe(load_text_records())
    print(f"{len(recs)} unique text records after de-duplication")
    rows = []
    for slice_name, (label, stype, quota) in TEXT_QUOTAS.items():
        pool = [r for r in recs if r["label"] == label and r["scam_type"] == stype
                and r["source"] not in NEVER_IN_EVAL
                and (r["origin"] == "real" or not args.eval_synth_source or r["source"] == args.eval_synth_source)]
        picked = pick_balanced(pool, int(quota * EXTRA))
        real = sum(r["origin"] == "real" for r in picked)
        flag = "" if len(picked) >= quota else "  <-- NOT ENOUGH, collect or generate more"
        print(f"  {slice_name:14} wanted {quota:3}, proposing {len(picked):3} ({real} real){flag}")
        for r in picked:
            rows.append({"slice": slice_name, **r, "tactics": ";".join(r["tactics"]), "keep": "yes", "note": ""})
    EVAL_DIR.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(EVAL_DIR / "eval_candidates.csv", index=False, encoding="utf-8-sig")

    links = read_jsonl(INTERIM / "links.jsonl")
    lrows = []
    for label, quota in LINK_QUOTAS.items():
        pool = [l for l in links if l["label"] == label]
        random.Random(42).shuffle(pool)
        pool.sort(key=lambda l: not l["india_hint"])  # India-targeted first
        for l in pool[: int(quota * EXTRA)]:
            lrows.append({**l, "keep": "yes", "note": ""})
    pd.DataFrame(lrows).to_csv(EVAL_DIR / "eval_links_candidates.csv", index=False, encoding="utf-8-sig")
    print("Now open eval/eval_candidates.csv and eval/eval_links_candidates.csv, check every row,"
          " fix labels, set keep=no for bad ones. Then run: python -m ml.src.build_splits freeze")


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(args):
    df = pd.read_csv(EVAL_DIR / "eval_candidates.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df = df[df["keep"].str.strip().str.lower() == "yes"]
    eval_recs, problems = [], 0
    for slice_name, (_, _, quota) in TEXT_QUOTAS.items():
        part = df[df["slice"] == slice_name].head(quota)
        if len(part) < quota:
            print(f"  warning: {slice_name} has only {len(part)} of {quota}")
        for _, row in part.iterrows():
            rec = {k: row[k] for k in ["id", "text", "label", "scam_type", "lang", "origin", "source", "channel"]}
            rec["tactics"] = [t for t in row["tactics"].split(";") if t]
            if rec["label"] == "legit":
                rec["scam_type"] = "none"
            errs = validate(rec)
            if errs:
                problems += 1
                print(f"  {rec['id']}: {'; '.join(errs)}")
                continue
            eval_recs.append(rec)
    if problems:
        raise SystemExit(f"{problems} rows have problems. Fix them in eval_candidates.csv and run freeze again.")
    write_jsonl(EVAL_DIR / "eval_set.jsonl", eval_recs)

    ldf = pd.read_csv(EVAL_DIR / "eval_links_candidates.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    ldf = ldf[ldf["keep"].str.strip().str.lower() == "yes"]
    eval_links = []
    for label, quota in LINK_QUOTAS.items():
        eval_links += [{"id": r["id"], "url": r["url"], "label": r["label"], "source": r["source"]}
                       for _, r in ldf[ldf["label"] == label].head(quota).iterrows()]
    write_jsonl(EVAL_DIR / "eval_links.jsonl", eval_links)

    # Train / val: everything else, minus anything too similar to an eval item.
    eval_ids = {r["id"] for r in eval_recs}
    eval_keys = [norm_key(r["text"]) for r in eval_recs]
    rest = [r for r in dedupe(load_text_records()) if r["id"] not in eval_ids
            and not (args.eval_synth_source and r["source"] == args.eval_synth_source)]
    rest_keys = [norm_key(r["text"]) for r in rest]
    scores = process.cdist(rest_keys, eval_keys, scorer=fuzz.token_set_ratio, workers=-1, score_cutoff=90)
    leak = scores.max(axis=1) >= 90 if len(eval_keys) else [False] * len(rest)
    train_pool = [r for r, bad in zip(rest, leak) if not bad]
    print(f"Removed {int(sum(leak))} training items that were near-copies of eval items")

    rnd = random.Random(42)
    groups = defaultdict(list)
    for r in train_pool:
        groups[(r["label"], r["scam_type"])].append(r)
    train, val = [], []
    for items in groups.values():
        rnd.shuffle(items)
        cut = max(1, int(len(items) * 0.1)) if len(items) >= 10 else 0
        val += items[:cut]
        train += items[cut:]
    write_jsonl(PROCESSED / "train.jsonl", train)
    write_jsonl(PROCESSED / "val.jsonl", val)

    eval_urls = {l["url"] for l in eval_links}
    write_jsonl(PROCESSED / "links_train.jsonl", [l for l in read_jsonl(INTERIM / "links.jsonl") if l["url"] not in eval_urls])

    fp = fingerprint(EVAL_DIR / "eval_set.jsonl")
    (EVAL_DIR / "FROZEN.txt").write_text(
        f"eval_set.jsonl sha256 {fp}\neval_links.jsonl sha256 {fingerprint(EVAL_DIR / 'eval_links.jsonl')}\n"
        "Do not edit these files after freezing. If you must, write down why in eval/CHANGELOG.md.\n")

    real_share = sum(r["origin"] == "real" for r in eval_recs) / max(1, len(eval_recs))
    print(f"\nEval set: {len(eval_recs)} texts ({real_share:.0%} real), {len(eval_links)} links")
    print("  by slice:", dict(Counter(r["scam_type"] for r in eval_recs)))
    print("  by lang: ", dict(Counter(r["lang"] for r in eval_recs)))
    print(f"Train: {len(train)}   Val: {len(val)}")
    print("  train labels:", dict(Counter(r["label"] for r in train)))
    print(f"Fingerprint written to eval/FROZEN.txt ({fp[:12]}...)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["propose", "freeze"])
    ap.add_argument("--eval-synth-source", default="", help="e.g. groq:openai/gpt-oss-20b")
    a = ap.parse_args()
    propose(a) if a.step == "propose" else freeze(a)
