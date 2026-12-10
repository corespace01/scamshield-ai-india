"""Collect phishing links (OpenPhish) and legit links (Tranco top sites + your own list).

Run from the repo root:  python -m ml.src.ingest_links
Output: data/interim/links.jsonl
Never open phishing links in your browser. Treat them as plain text only.
"""
import csv
import io
import zipfile
from pathlib import Path

import requests
import tldextract

from .io_utils import write_jsonl
from .textutils import make_id

OPENPHISH = "https://raw.githubusercontent.com/openphish/public_feed/main/feed.txt"
TRANCO = "https://tranco-list.eu/top-1m.csv.zip"
MANUAL = Path("data/manual/links.csv")  # columns: url,label,where_found  (label = phishing or legit)
OUT = Path("data/interim/links.jsonl")

# Words that suggest a phishing link targets Indian users.
INDIA_HINTS = ["sbi", "hdfc", "icici", "axis", "kotak", "pnb", "paytm", "phonepe", "upi", "aadhaar", "uidai",
               "kyc", "incometax", "epfo", "bescom", "tneb", "msedcl", "electricity", "bijli", "india",
               "indiapost", "fastag", "rbi", "irctc", "jio", "airtel", "bsnl", "flipkart", "myntra", "meesho"]


def rec(url, label, source, origin="real"):
    url = url.strip()
    return {"id": make_id(source, url), "url": url, "label": label,
            "india_hint": any(h in url.lower() for h in INDIA_HINTS), "source": source, "origin": origin}


def openphish() -> list[dict]:
    print("Downloading OpenPhish feed")
    text = requests.get(OPENPHISH, timeout=60).text
    return [rec(u, "phishing", "openphish") for u in text.splitlines() if u.startswith("http")]


def tranco(top_n=20000) -> list[dict]:
    raw = Path("data/raw/tranco.csv")
    if not raw.exists():
        print("Downloading Tranco list (about 10 MB)")
        resp = requests.get(TRANCO, timeout=120)
        resp.raise_for_status()
        raw.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
            raw.write_bytes(z.read(z.namelist()[0]))
    out = []
    with raw.open() as f:
        for rank, domain in csv.reader(f):
            if int(rank) > top_n:
                break
            ext = tldextract.extract(domain)
            # Keep Indian sites: .in domains or domains with an Indian brand word.
            if ext.suffix.endswith("in") or any(h == ext.domain for h in INDIA_HINTS):
                out.append(rec(f"https://{domain}/", "legit", "tranco"))
    return out


def manual() -> list[dict]:
    if not MANUAL.exists():
        return []
    with MANUAL.open(encoding="utf-8-sig") as f:
        return [rec(r["url"], r["label"].strip().lower(), "manual") for r in csv.DictReader(f) if r.get("url")]


if __name__ == "__main__":
    links = openphish() + tranco() + manual()
    seen, unique = set(), []
    for l in links:
        if l["url"] not in seen and l["label"] in {"phishing", "legit"}:
            seen.add(l["url"])
            unique.append(l)
    write_jsonl(OUT, unique)
    ph = sum(l["label"] == "phishing" for l in unique)
    india = sum(l["india_hint"] and l["label"] == "phishing" for l in unique)
    print(f"Wrote {len(unique)} links to {OUT}: {ph} phishing ({india} look India-targeted), {len(unique) - ph} legit")
