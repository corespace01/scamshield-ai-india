# Data schema

Every text record (one JSON object per line in a .jsonl file):

| Field | Values | Example |
| --- | --- | --- |
| id | source prefix + hash | manual-217614ba1d63 |
| text | the message, personal data masked | Aapka KYC pending hai... |
| label | scam, legit | scam |
| scam_type | bank_kyc, electricity, customer_care, investment, job, other_scam, none | bank_kyc |
| lang | en, hi, hinglish | hinglish |
| tactics | list of urgency, fear, authority, greed | ["urgency", "fear"] |
| origin | real, synthetic | real |
| source | where it came from | manual:collected |
| channel | sms, whatsapp, call_transcript, email, other | sms |

Rules: legit messages always have scam_type none. Scams never have scam_type none.
