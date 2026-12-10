"""Download Indian scam datasets from the Hugging Face Hub and convert them.

Run from the repo root:  python -m ml.src.ingest_hf
Output: one file per dataset in data/interim/
"""
from pathlib import Path

from datasets import load_dataset

from .io_utils import write_jsonl
from .schema import validate
from .textutils import make_record

# Map each dataset's own category names to our scam types.
# Anything not listed becomes "other_scam".
TYPE_MAP = {
    "bank_kyc": "bank_kyc", "kyc scam": "bank_kyc", "otp phishing": "bank_kyc",
    "aadhaar": "bank_kyc", "bank": "bank_kyc",
    "investment scam": "investment", "investment": "investment",
    "job": "job", "job scam": "job", "recruitment": "job",
    "electricity": "electricity",
    "customer care": "customer_care", "customer_care": "customer_care", "refund": "customer_care",
}

DATASETS = [
    {
        # Hinglish phone call scripts, Apache-2.0. Looks generated, so origin = synthetic.
        "name": "ysangam/Indian_Cyber_Scam_PhoneCall_Hinglish_Dataset",
        "short": "hf_ysangam",
        "text": "text",
        "label": lambda row: "scam" if int(row["label"]) == 1 else "legit",
        "type": lambda row: row.get("scam_category") or "",
        "tactics": lambda row: ["urgency"] if str(row.get("urgency_level", "")).lower() == "high" else [],
        "origin": "synthetic",
        "channel": "call_transcript",
    },
    {
        # Indian SMS with fraud / legit labels, OpenRAIL. Messages look real, labels are noisy.
        "name": "haxrits/ScamShield-IN",
        "short": "hf_scamshield_in",
        "text": "message",
        "label": lambda row: "scam" if str(row["label"]).lower() == "fraud" else "legit",
        "type": lambda row: row.get("fraud_type") or "",
        "tactics": lambda row: [],
        "origin": "real",
        "channel": "sms",
    },
]


def map_type(raw: str) -> str:
    return TYPE_MAP.get(str(raw).strip().lower(), "other_scam")


def convert(cfg) -> list[dict]:
    print("Loading", cfg["name"])
    ds = load_dataset(cfg["name"], split="train")
    out, bad = [], 0
    for row in ds:
        text = row.get(cfg["text"])
        if not text:
            bad += 1
            continue
        rec = make_record(
            text,
            cfg["label"](row),
            map_type(cfg["type"](row)),
            source=cfg["short"],
            origin=cfg["origin"],
            channel=cfg["channel"],
            tactics=cfg["tactics"](row),
        )
        if validate(rec):
            bad += 1
            continue
        out.append(rec)
    print(f"  kept {len(out)}, skipped {bad}")
    return out


if __name__ == "__main__":
    for cfg in DATASETS:
        recs = convert(cfg)
        path = Path("data/interim") / f"{cfg['short']}.jsonl"
        write_jsonl(path, recs)
        print(f"  wrote {path}")
