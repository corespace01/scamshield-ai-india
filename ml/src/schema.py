"""The one record format every data file in ScamShield AI uses."""

LABELS = {"scam", "legit"}
SCAM_TYPES = {
    "bank_kyc",        # fake bank, KYC, PAN, Aadhaar, OTP requests
    "electricity",     # electricity bill disconnection
    "customer_care",   # fake helpline, refund, screen-share apps
    "investment",      # stock tips, trading groups, crypto
    "job",             # fake interview calls, registration fees
    "other_scam",      # any other scam (lottery, parcel, digital arrest...)
    "none",            # legit messages
}
LANGS = {"en", "hi", "hinglish"}
TACTICS = {"urgency", "fear", "authority", "greed"}
ORIGINS = {"real", "synthetic"}
CHANNELS = {"sms", "whatsapp", "call_transcript", "email", "other"}

REQUIRED = ["id", "text", "label", "scam_type", "lang", "tactics", "origin", "source", "channel"]


def validate(rec: dict) -> list[str]:
    """Return a list of problems. An empty list means the record is valid."""
    errors = [f"missing field: {k}" for k in REQUIRED if k not in rec]
    if errors:
        return errors
    if not isinstance(rec["text"], str) or len(rec["text"].strip()) < 5:
        errors.append("text is empty or too short")
    if rec["label"] not in LABELS:
        errors.append(f"bad label: {rec['label']}")
    if rec["scam_type"] not in SCAM_TYPES:
        errors.append(f"bad scam_type: {rec['scam_type']}")
    if rec["label"] == "legit" and rec["scam_type"] != "none":
        errors.append("legit messages must have scam_type 'none'")
    if rec["label"] == "scam" and rec["scam_type"] == "none":
        errors.append("scam messages need a scam_type other than 'none'")
    if rec["lang"] not in LANGS:
        errors.append(f"bad lang: {rec['lang']}")
    if not isinstance(rec["tactics"], list) or not set(rec["tactics"]) <= TACTICS:
        errors.append(f"bad tactics: {rec['tactics']}")
    if rec["origin"] not in ORIGINS:
        errors.append(f"bad origin: {rec['origin']}")
    if rec["channel"] not in CHANNELS:
        errors.append(f"bad channel: {rec['channel']}")
    return errors
