"""Generate Hinglish, Hindi and English scam and legit look-alike messages with Groq (free tier).

Run from the repo root:
    python -m ml.src.generate_synthetic --per-combo 8 --rounds 3
Output: data/interim/synthetic_<model>.jsonl  (appends, so you can stop and re-run safely)
Needs GROQ_API_KEY in your .env file.
"""
import argparse
import itertools
import json
import os
import random
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

from .io_utils import append_jsonl, read_jsonl
from .schema import TACTICS, validate
from .textutils import make_record

API = "https://api.groq.com/openai/v1/chat/completions"

SCENARIOS = {
    "bank_kyc": {
        "scam": "a fake bank or KYC message: account blocked, PAN or Aadhaar not linked, KYC expiring, asks to click a link, share OTP, or call a number",
        "legit": "a genuine bank message: OTP with a 'do not share' warning, debit or credit alert, statement ready, official KYC reminder that says to visit the branch or official app",
    },
    "electricity": {
        "scam": "a fake electricity bill scam: power will be cut tonight because last bill was not updated, call the 'electricity officer' on a personal mobile number or install an app",
        "legit": "a genuine electricity bill message from a state power company: bill amount, due date, pay through the official app or website, no threats",
    },
    "customer_care": {
        "scam": "a fake customer care or refund scam: fake helpline for a bank, courier or shopping site, asks to install AnyDesk, TeamViewer or QuickSupport, or to approve a UPI request to get a refund",
        "legit": "a genuine customer support message: ticket number created, refund processed to original payment method, rate your support experience",
    },
    "investment": {
        "scam": "an investment or trading group scam: WhatsApp or Telegram VIP stock tips group, guaranteed daily returns, IPO allotment, crypto doubling, pay to join",
        "legit": "a genuine investment message: SEBI-registered broker trade confirmation, mutual fund SIP debited, contract note emailed, no promised returns",
    },
    "job": {
        "scam": "a fake job or interview scam: robocall style 'press 1', part-time job paying daily, registration or training fee, asks for OTP or Aadhaar before interview, like YouTube videos for money",
        "legit": "a genuine job message: interview scheduled through a known job portal, HR email from company domain, no fees, application status update",
    },
}

LANG_GUIDE = {
    "en": "Indian English, the way Indian SMS and WhatsApp messages are really written",
    "hinglish": "Hinglish: Hindi written in English letters mixed with English words, e.g. 'aapka account band ho jayega'",
    "hi": "Hindi in Devanagari script, with common English words like bank, KYC, OTP, link left in English",
}
CHANNELS = ["sms", "whatsapp", "call_transcript"]
STYLES = ["short and blunt", "polite and formal", "with spelling mistakes and missing punctuation", "with emojis", "long and detailed"]

SYSTEM = (
    "You create realistic training data for an Indian scam-detection research project. "
    "Messages must look like real Indian SMS, WhatsApp texts or phone call transcripts. "
    "Use made-up names, fake numbers written as 98XXXXXX10 and fake links. Never use real people's details. "
    "Reply with JSON only."
)


def build_prompt(scam_type, label, lang, channel, style, n):
    tactic_note = (
        "For each message list which tactics it uses from: urgency, fear, authority, greed."
        if label == "scam" else "Legit messages normally use no manipulation tactics, so tactics is usually []."
    )
    return (
        f"Write {n} different messages. Each is {SCENARIOS[scam_type][label]}.\n"
        f"Language: {LANG_GUIDE[lang]}.\nChannel: {channel}. Style: {style}.\n"
        f"Vary the sender, bank or company, amounts and wording. {tactic_note}\n"
        'Return: {"messages": [{"text": "...", "tactics": ["urgency"]}]}'
    )


def call_groq(prompt, model, key, retries=5):
    body = {
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
        "temperature": 1.0,
        "response_format": {"type": "json_object"},
    }
    if model.startswith("openai/gpt-oss"):
        body["reasoning_effort"] = "low"  # fewer hidden reasoning tokens = more messages per minute
    for attempt in range(retries):
        r = requests.post(API, headers={"Authorization": f"Bearer {key}"}, json=body, timeout=120)
        if r.status_code == 429:
            wait = float(r.headers.get("retry-after", 20))
            print(f"  rate limited, waiting {wait:.0f}s")
            time.sleep(wait + 1)
            continue
        if r.status_code >= 500:
            time.sleep(5 * (attempt + 1))
            continue
        r.raise_for_status()
        content = r.json()["choices"][0]["message"]["content"]
        try:
            return json.loads(content).get("messages", [])
        except json.JSONDecodeError:
            print("  bad JSON, retrying")
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="openai/gpt-oss-120b")
    ap.add_argument("--per-combo", type=int, default=8, help="messages per API call")
    ap.add_argument("--rounds", type=int, default=1, help="passes over every combination")
    ap.add_argument("--sleep", type=float, default=4.0, help="seconds between calls")
    ap.add_argument("--limit-calls", type=int, default=0, help="stop after this many calls (0 = no limit)")
    args = ap.parse_args()

    load_dotenv()
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        raise SystemExit("GROQ_API_KEY missing. Put it in your .env file.")

    out = Path("data/interim") / f"synthetic_{args.model.split('/')[-1]}.jsonl"
    seen = {r["text"] for r in read_jsonl(out)}
    print(f"{len(seen)} messages already in {out}")

    combos = list(itertools.product(SCENARIOS, ["scam", "legit"], LANG_GUIDE))
    calls = 0
    for rnd in range(args.rounds):
        random.shuffle(combos)
        for scam_type, label, lang in combos:
            channel, style = random.choice(CHANNELS), random.choice(STYLES)
            msgs = call_groq(build_prompt(scam_type, label, lang, channel, style, args.per_combo), args.model, key)
            calls += 1
            new = []
            for m in msgs:
                text = (m.get("text") or "").strip()
                tactics = [t for t in m.get("tactics", []) if t in TACTICS] if label == "scam" else []
                rec = make_record(text, label, scam_type, source=f"groq:{args.model}", origin="synthetic",
                                  channel=channel, tactics=tactics, lang=lang, mask=False)
                if text and text not in seen and not validate(rec):
                    seen.add(text)
                    new.append(rec)
            append_jsonl(out, new)
            print(f"round {rnd + 1} call {calls}: {scam_type}/{label}/{lang}/{channel} +{len(new)} (total {len(seen)})")
            if args.limit_calls and calls >= args.limit_calls:
                return
            time.sleep(args.sleep)


if __name__ == "__main__":
    main()
