from ml.src.textutils import clean_text, detect_lang, mask_pii, norm_key, make_record
from ml.src.schema import validate


def test_lang():
    assert detect_lang("Your account will be blocked today") == "en"
    assert detect_lang("Aapka bijli connection aaj raat band ho jayega") == "hinglish"
    assert detect_lang("आपका बिजली कनेक्शन आज रात काट दिया जाएगा") == "hi"


def test_mask():
    out = mask_pii("Call 9876543210 or +91 98765 43210, pay to fraud@ybl, mail a@b.com, A/c 123456789012")
    assert "9876543210" not in out and "<PHONE>" in out
    assert "<UPI>" in out and "<EMAIL>" in out and "<NUMBER>" in out


def test_norm_key_matches_near_duplicates():
    a = norm_key("Dear customer, your KYC expires on 12/12. Visit http://sbi-kyc.xyz now")
    b = norm_key("Dear Customer your KYC expires on 15/12 visit http://sbi-kyc2.top NOW!")
    assert a == b


def test_record_is_valid():
    r = make_record("Aapka KYC update nahi hua, abhi link par click karein", "scam", "bank_kyc", "manual", "real", tactics=["urgency"])
    assert validate(r) == []
    assert r["lang"] == "hinglish"
