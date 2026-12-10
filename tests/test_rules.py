from ml.src.rules_baseline import score_text, score_url


def test_obvious_scams_are_caught():
    assert score_text("Install AnyDesk to get your refund, share the code")["label"] == "scam"
    assert score_text("Aaj raat bijli kat jayegi, turant 98XXXXXX10 par call karein")["label"] == "scam"


def test_real_otp_is_not_flagged():
    assert score_text("Your OTP for login is 482913. Do not share it with anyone. -HDFC Bank")["label"] == "legit"


def test_urls():
    assert score_url("http://sbi-kyc-update.xyz/login")["label"] == "phishing"
    assert score_url("https://onlinesbi.sbi/")["label"] == "legit"
    assert score_url("https://www.sbi.co.in/")["label"] == "legit"
