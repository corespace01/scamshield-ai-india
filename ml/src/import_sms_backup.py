"""Turn an Android 'SMS Backup & Restore' XML file into a CSV you can label.

Run:  python -m ml.src.import_sms_backup path/to/sms-backup.xml
Output: data/manual/private_inbox.csv (ignored by Git, stays on your laptop)
Open it in Excel or Google Sheets, fill the label columns, delete rows you do not want.
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

from .textutils import clean_text, mask_pii

OUT = Path("data/manual/private_inbox.csv")


def main(xml_path: str):
    root = ET.parse(xml_path).getroot()
    rows = []
    for sms in root.iter("sms"):
        if sms.get("type") != "1":  # 1 = received; skip messages you sent
            continue
        body = clean_text(sms.get("body", ""))
        if len(body) < 15:
            continue
        sender = sms.get("address", "")
        # Business senders look like 'VM-SBIBNK'. Personal numbers are masked.
        sender = sender if any(c.isalpha() for c in sender) else "<PERSONAL>"
        rows.append({"text": mask_pii(body), "label": "", "scam_type": "", "tactics": "",
                     "channel": "sms", "lang": "", "where_found": f"inbox:{sender}"})
    df = pd.DataFrame(rows).drop_duplicates(subset="text")
    # Keep business messages only: they are the useful hard negatives (OTP, bills, offers).
    df = df[~df["where_found"].str.endswith("<PERSONAL>")]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False, encoding="utf-8-sig")
    print(f"Wrote {len(df)} messages to {OUT}. Label them, then run ingest_manual.")


if __name__ == "__main__":
    main(sys.argv[1])
