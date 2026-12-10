"""Score a detector on the frozen eval set and write a report.

Run from the repo root:  python -m eval.run_eval --predictor rules
Output: eval/reports/<date>_<predictor>.md and .json
Later phases add --predictor model and --predictor full.
"""
import argparse
import json
import statistics
import time
from collections import defaultdict
from datetime import date
from pathlib import Path

from ml.src.io_utils import read_jsonl
from ml.src import rules_baseline

EVAL_DIR = Path("eval")


def get_predictors(name):
    if name == "rules":
        return rules_baseline.score_text, rules_baseline.score_url
    raise SystemExit(f"Unknown predictor {name}. Only 'rules' exists in Phase 1.")


def pct(a, b):
    return 100.0 * a / b if b else float("nan")


def evaluate(predictor):
    text_fn, url_fn = get_predictors(predictor)
    items = read_jsonl(EVAL_DIR / "eval_set.jsonl")
    links = read_jsonl(EVAL_DIR / "eval_links.jsonl")
    if not items:
        raise SystemExit("eval/eval_set.jsonl is empty. Run build_splits propose and freeze first.")

    latencies, errors = [], []
    tp = fp = fn = tn = 0
    by_type = defaultdict(lambda: [0, 0])  # caught, total
    by_lang = defaultdict(lambda: [0, 0])
    type_correct = 0
    for it in items:
        t0 = time.perf_counter()
        pred = text_fn(it["text"])
        latencies.append((time.perf_counter() - t0) * 1000)
        is_scam, said_scam = it["label"] == "scam", pred["label"] == "scam"
        if is_scam:
            by_type[it["scam_type"]][1] += 1
            by_lang[it["lang"]][1] += 1
            if said_scam:
                tp += 1
                by_type[it["scam_type"]][0] += 1
                by_lang[it["lang"]][0] += 1
                type_correct += pred["scam_type"] == it["scam_type"]
            else:
                fn += 1
                errors.append(("missed scam", it, pred))
        else:
            if said_scam:
                fp += 1
                errors.append(("false alarm", it, pred))
            else:
                tn += 1

    ltp = lfp = lfn = ltn = 0
    for l in links:
        p = url_fn(l["url"])["label"] == "phishing"
        if l["label"] == "phishing":
            ltp += p
            lfn += not p
        else:
            lfp += p
            ltn += not p

    lat = sorted(latencies)
    return {
        "date": str(date.today()), "predictor": predictor, "n_text": len(items), "n_links": len(links),
        "detection_rate": pct(tp, tp + fn), "false_alarm_rate": pct(fp, fp + tn),
        "precision": pct(tp, tp + fp), "scam_type_accuracy": pct(type_correct, tp),
        "per_type_detection": {k: pct(c, n) for k, (c, n) in sorted(by_type.items())},
        "per_lang_detection": {k: pct(c, n) for k, (c, n) in sorted(by_lang.items())},
        "link_detection_rate": pct(ltp, ltp + lfn), "link_false_alarm_rate": pct(lfp, lfp + ltn),
        "latency_ms_p50": statistics.median(lat), "latency_ms_p95": lat[int(0.95 * (len(lat) - 1))],
        "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "errors": [{"kind": k, "id": i["id"], "text": i["text"], "truth": i["scam_type"],
                    "score": p.get("score"), "reasons": p.get("reasons", [])} for k, i, p in errors],
    }


def to_markdown(r):
    f = lambda x: "n/a" if x != x else f"{x:.1f}%"
    lines = [f"# Eval report: {r['predictor']} ({r['date']})", "",
             f"{r['n_text']} text items, {r['n_links']} links.", "",
             "| Metric | Value |", "| --- | --- |",
             f"| Detection rate | {f(r['detection_rate'])} |",
             f"| False-alarm rate | {f(r['false_alarm_rate'])} |",
             f"| Precision | {f(r['precision'])} |",
             f"| Scam type correct (of caught) | {f(r['scam_type_accuracy'])} |",
             f"| Link detection rate | {f(r['link_detection_rate'])} |",
             f"| Link false-alarm rate | {f(r['link_false_alarm_rate'])} |",
             f"| Latency p50 / p95 | {r['latency_ms_p50']:.2f} ms / {r['latency_ms_p95']:.2f} ms |", "",
             "## Detection by scam type", "", "| Type | Detection |", "| --- | --- |"]
    lines += [f"| {k} | {f(v)} |" for k, v in r["per_type_detection"].items()]
    lines += ["", "## Detection by language", "", "| Language | Detection |", "| --- | --- |"]
    lines += [f"| {k} | {f(v)} |" for k, v in r["per_lang_detection"].items()]
    lines += ["", "## First 15 errors", ""]
    lines += [f"- **{e['kind']}** ({e['truth']}, score {e['score']}): {e['text'][:140]}" for e in r["errors"][:15]]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--predictor", default="rules")
    args = ap.parse_args()
    res = evaluate(args.predictor)
    out = EVAL_DIR / "reports"
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{res['date']}_{args.predictor}"
    (out / f"{stem}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / f"{stem}.md").write_text(to_markdown(res), encoding="utf-8")
    print(to_markdown(res).split("## First")[0])
    print(f"Saved eval/reports/{stem}.md")
