"""Cleaning helpers shared by every ingest script."""
import hashlib
import re
import unicodedata

DEVANAGARI = re.compile(r"[ऀ-ॿ]")
LATIN = re.compile(r"[A-Za-z]")

# Common Hindi words written in English letters. Two or more hits = Hinglish.
HINGLISH_WORDS = {
    "aap", "aapka", "aapke", "aapki", "apna", "apne", "hai", "hain", "ho", "hoga", "hogi",
    "nahi", "nahin", "kya", "kar", "karo", "karein", "kare", "karne", "karna", "kiya",
    "abhi", "turant", "jaldi", "band", "jayega", "jaega", "jayegi", "raha", "rahi", "rahe",
    "mein", "main", "ko", "ki", "ka", "ke", "se", "par", "pe", "aur", "ya", "bhi", "sirf",
    "paisa", "paise", "rupaye", "khata", "bijli", "bill", "naukri", "kripya", "dhanyavad",
    "ji", "bhai", "sir", "madam", "kal", "aaj", "raat", "wala", "wali", "dijiye", "kijiye",
    "bataiye", "batao", "bhejo", "bhejein", "milega", "milegi", "lijiye", "chahiye",
}

PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
UPI = re.compile(r"\b[\w.-]{2,}@(?:ok\w+|ybl|ibl|axl|paytm|upi|apl|yapl|ptyes|ptsbi|ptaxis|pthdfc)\b", re.I)
LONG_NUMBER = re.compile(r"(?<!\d)\d{9,18}(?!\d)")
URL = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|in|net|org|xyz|top|info|co|ly|site|online|link|app|apk)(?:/\S*)?\b", re.I)


def clean_text(text: str) -> str:
    """Normalise unicode and whitespace. Keeps emojis, links and Hindi script."""
    text = unicodedata.normalize("NFC", str(text))
    text = text.replace("​", "").replace("﻿", "")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def mask_pii(text: str) -> str:
    """Replace personal data with placeholders. UPI first, so it is not read as an email."""
    text = UPI.sub("<UPI>", text)
    text = EMAIL.sub("<EMAIL>", text)
    text = PHONE.sub("<PHONE>", text)
    text = LONG_NUMBER.sub("<NUMBER>", text)
    return text


def detect_lang(text: str) -> str:
    """Return 'hi', 'hinglish' or 'en' using simple, explainable rules."""
    deva = len(DEVANAGARI.findall(text))
    latin = len(LATIN.findall(text))
    if deva and deva >= 0.3 * (deva + latin):
        return "hi"
    words = re.findall(r"[a-z]+", text.lower())
    hits = sum(1 for w in words if w in HINGLISH_WORDS)
    if hits >= 2 or (words and hits / len(words) >= 0.15 and hits >= 1 and len(words) <= 8):
        return "hinglish"
    return "en"


def norm_key(text: str) -> str:
    """A loose fingerprint for finding duplicates: lowercase, digits and links blanked."""
    t = URL.sub(" url ", text.lower())
    t = re.sub(r"<\w+>", " ", t)
    t = re.sub(r"\d+", "0", t)
    t = re.sub(r"[^\wऀ-ॿ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def make_id(source: str, text: str) -> str:
    h = hashlib.sha1(f"{source}|{text}".encode("utf-8")).hexdigest()[:12]
    return f"{source.split(':')[0]}-{h}"


def make_record(text, label, scam_type, source, origin, channel="sms", tactics=None, lang=None, mask=True):
    """Build one schema record from raw values."""
    text = clean_text(text)
    if mask:
        text = mask_pii(text)
    return {
        "id": make_id(source, text),
        "text": text,
        "label": label,
        "scam_type": scam_type if label == "scam" else "none",
        "lang": lang or detect_lang(text),
        "tactics": sorted(set(tactics or [])),
        "origin": origin,
        "source": source,
        "channel": channel,
    }
