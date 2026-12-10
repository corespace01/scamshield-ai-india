"""Read every CSV in data/manual/ that you filled in by hand, check it, and convert it.

Run from the repo root:  python -m ml.src.ingest_manual
Output: data/interim/manual.jsonl
Rows with problems are printed with their row number so you can fix them.
"""
from pathlib import Path

import pandas as pd

from .io_utils import write_jsonl
from .schema import validate
from .textutils import make_record

MANUAL_DIR = Path("data/manual")
OUT = Path("data/interim/manual.jsonl")


def convert_file(path: Path) -> tuple[list[dict], int]:
    df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    good, bad = [], 0
    for i, row in df.iterrows():
        if not row.get("label", "").strip():
            continue  # not labelled yet, skip quietly
        tactics = [t.strip() for t in row.get("tactics", "").split(";") if t.strip()]
        rec = make_record(
            row["text"],
            row["label"].strip().lower(),
            (row.get("scam_type", "") or "none").strip().lower(),
            source=f"manual:{path.stem}",
            origin="real",
            channel=(row.get("channel", "") or "sms").strip().lower(),
            tactics=tactics,
            lang=(row.get("lang", "").strip().lower() or None),
        )
        problems = validate(rec)
        if problems:
            bad += 1
            print(f"  {path.name} row {i + 2}: {'; '.join(problems)}")
            continue
        good.append(rec)
    return good, bad


if __name__ == "__main__":
    all_recs, all_bad = [], 0
    for path in sorted(MANUAL_DIR.glob("*.csv")):
        if path.name.endswith("_template.csv"):
            continue
        recs, bad = convert_file(path)
        print(f"{path.name}: {len(recs)} good, {bad} with problems")
        all_recs += recs
        all_bad += bad
    write_jsonl(OUT, all_recs)
    print(f"Wrote {len(all_recs)} records to {OUT}. Fix the {all_bad} rows above, then run again.")
