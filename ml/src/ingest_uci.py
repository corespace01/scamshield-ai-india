"""Download the UCI SMS Spam Collection and convert it to our schema.

Run from the repo root:  python -m ml.src.ingest_uci
Output: data/interim/uci.jsonl
"""
import io
import zipfile
from pathlib import Path

import requests

from .io_utils import write_jsonl
from .schema import validate
from .textutils import make_record

URL = "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip"
RAW = Path("data/raw/uci")
OUT = Path("data/interim/uci.jsonl")


def download() -> Path:
    target = RAW / "SMSSpamCollection"
    if target.exists():
        print("Already downloaded:", target)
        return target
    RAW.mkdir(parents=True, exist_ok=True)
    print("Downloading", URL)
    resp = requests.get(URL, timeout=60)
    resp.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
        z.extractall(RAW)
    return target


def convert(path: Path) -> list[dict]:
    records = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "\t" not in line:
            continue
        tag, text = line.split("\t", 1)
        # UCI "spam" is mostly prize and marketing spam, not Indian scams.
        # We keep it as weak training data for English and never put it in the eval set.
        label = "scam" if tag == "spam" else "legit"
        records.append(make_record(text, label, "other_scam", source="uci", origin="real"))
    return records


if __name__ == "__main__":
    recs = [r for r in convert(download()) if not validate(r)]
    n = write_jsonl(OUT, recs)
    scams = sum(r["label"] == "scam" for r in recs)
    print(f"Wrote {n} records to {OUT} ({scams} scam, {n - scams} legit)")
