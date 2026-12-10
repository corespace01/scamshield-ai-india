"""A rules-only scam detector. It is the baseline every later model must beat.

Each rule is a regular expression with a weight. The score is the sum of weights
of rules that match, capped at 1.0. Score >= THRESHOLD means 'scam'.
"""
import re
from urllib.parse import urlparse

THRESHOLD = 0.5

# Red flags: strong signals in English, Hinglish and Hindi.
RED_FLAGS = [
    (r"\b(anydesk|teamviewer|quick ?support|rustdesk|airdroid)\b", 0.6, "screen-share app"),
    (r"\.apk\b", 0.6, "apk file link"),
    (r"\b(share|send|tell|bata\w*|bhej\w*)\b.{0,25}\botp\b|\botp\b.{0,25}\b(share|send|bata\w*|bhej\w*|de do|dijiye)\b|ओटीपी", 0.5, "asks for OTP"),
    (r"\b(kyc|pan|aadhaa?r)\b.{0,40}\b(block|suspend|expire|band|update|link|pending)", 0.4, "KYC threat"),
    (r"\b(account|a/c|khata)\b.{0,30}\b(block|suspend|freeze|band|deactivat)", 0.4, "account block threat"),
    (r"(electricity|bijli|power|बिजली).{0,60}(disconnect|cut|kat|band|काट|बंद)", 0.5, "power cut threat"),
    (r"\b(registration|training|security|processing) (fee|charge)s?\b|\bfee\b.{0,30}\b(job|interview|joining)\b", 0.5, "job fee"),
    (r"\bpress (1|one)\b|\b1 dabaye\w*\b", 0.4, "robocall press 1"),
    (r"\b(part[- ]?time|work from home|ghar baithe)\b.{0,50}(earn|kamay|daily|per day|₹|rs)", 0.4, "part-time job pay"),
    (r"\b(guaranteed|assured|fixed)\b.{0,30}\b(return|profit|income)\b|\b\d{2,3}% (return|profit)\b", 0.5, "guaranteed returns"),
    (r"\b(vip|premium)\b.{0,30}\b(group|channel|tips)\b|\b(telegram|whatsapp) group\b.{0,40}\b(stock|share|trading|ipo|crypto)", 0.4, "trading group"),
    (r"\b(refund|cashback)\b.{0,40}\b(upi|collect|approve|pin|request)\b", 0.4, "refund via UPI"),
    (r"<UPI>|\bupi pin\b", 0.3, "UPI id or PIN"),
    (r"\b(lottery|lucky draw|you have won|winner|jeet\w*|इनाम)\b", 0.4, "prize"),
    (r"\b(customer care|helpline|support)\b.{0,40}(<PHONE>|\d{5}[ -]?\d{5}|98X+)", 0.3, "helpline on a mobile number"),
    (r"\b(bit\.ly|tinyurl|is\.gd|cutt\.ly|rb\.gy|t\.ly)\b", 0.3, "short link"),
    (r"https?://\S+\.(xyz|top|click|link|online|site|info|buzz|live|shop)\b", 0.3, "cheap domain link"),
]

# Manipulation tactics, used for highlighting and as weaker signals.
TACTICS = {
    "urgency": (r"\b(urgent|immediately|turant|abhi|jaldi|today|tonight|aaj raat|within \d+ ?(hours?|hrs|minutes?|mins?)|last (date|chance)|turant)\b|तुरंत|आज रात", 0.15),
    "fear": (r"\b(block|blocked|suspend|disconnect|legal action|police|arrest|penalty|band ho|kat (diya|jayega))\b|बंद|गिरफ्तार", 0.15),
    "authority": (r"\b(rbi|sebi|bank manager|officer|government|govt|income tax|trai|electricity board|cyber cell|adhikari)\b", 0.1),
    "greed": (r"\b(won|prize|reward|bonus|cashback|profit|earn|double|free gift|lakh|crore)\b|इनाम|मुफ्त", 0.15),
}

SAFE_HINTS = [
    (r"\b(do not|don't|never) share\b.{0,40}\b(otp|pin|password)\b|किसी के साथ साझा न करें", -0.4, "says do not share OTP"),
    (r"\b(is|are) your (otp|one time password|verification code)\b", -0.2, "plain OTP delivery"),
]

TYPE_KEYWORDS = {
    "electricity": r"electricity|bijli|power cut|bill.{0,20}(update|disconnect)|बिजली",
    "customer_care": r"customer care|helpline|anydesk|teamviewer|refund|quick ?support",
    "investment": r"stock|trading|ipo|crypto|invest|return|sebi|share market",
    "job": r"\bjob\b|interview|hr\b|salary|naukri|part[- ]?time|registration fee|work from home",
    "bank_kyc": r"kyc|pan|aadhaa?r|bank|a/c|account|otp|card",
}


def score_text(text: str) -> dict:
    t = text.lower()
    score, reasons, tactics = 0.0, [], []
    for pat, w, name in RED_FLAGS + SAFE_HINTS:
        if re.search(pat, t, re.I):
            score += w
            reasons.append(name)
    for name, (pat, w) in TACTICS.items():
        if re.search(pat, t, re.I):
            score += w
            tactics.append(name)
    score = max(0.0, min(1.0, score))
    label = "scam" if score >= THRESHOLD else "legit"
    stype = "none"
    if label == "scam":
        stype = next((k for k, p in TYPE_KEYWORDS.items() if re.search(p, t, re.I)), "other_scam")
    return {"label": label, "score": round(score, 3), "scam_type": stype, "tactics": tactics, "reasons": reasons}


SUSPICIOUS_TLDS = {"xyz", "top", "click", "link", "online", "site", "info", "buzz", "live", "shop", "icu", "cfd", "sbs", "rest"}
BRANDS = ["sbi", "hdfc", "icici", "axis", "kotak", "paytm", "phonepe", "uidai", "incometax", "epfo", "irctc",
          "amazon", "flipkart", "paypal", "microsoft", "apple", "netflix", "whatsapp", "google", "india post"]


def score_url(url: str) -> dict:
    u = url.lower()
    host = urlparse(u if "://" in u else "http://" + u).hostname or ""
    parts = host.split(".")
    tld = parts[-1] if parts else ""
    score, reasons = 0.0, []
    checks = [
        (re.fullmatch(r"[\d.]+", host) is not None, 0.5, "IP address instead of a name"),
        (tld in SUSPICIOUS_TLDS, 0.35, f"cheap TLD .{tld}"),
        (host.count("-") >= 2, 0.2, "many hyphens"),
        (len(parts) >= 4, 0.2, "many subdomains"),
        (u.startswith("http://"), 0.1, "no https"),
        (any(k in u for k in ["login", "verify", "update", "kyc", "secure", "account", "wallet", "reward"]), 0.2, "bait word"),
        (".apk" in u, 0.6, "apk download"),
        ("@" in u.split("//")[-1].split("/")[0], 0.4, "@ in host"),
    ]
    for hit, w, name in checks:
        if hit:
            score += w
            reasons.append(name)
    # Brand name used, but the real domain is not the brand's.
    registered = ".".join(parts[-3:]) if tld == "in" and len(parts) >= 3 and parts[-2] in {"co", "gov", "nic"} else ".".join(parts[-2:])
    for b in BRANDS:
        if b.replace(" ", "") in host and not registered.startswith(b.replace(" ", "")):
            score += 0.4
            reasons.append(f"uses brand '{b}' on another domain")
            break
    score = min(1.0, score)
    return {"label": "phishing" if score >= THRESHOLD else "legit", "score": round(score, 3), "reasons": reasons}
