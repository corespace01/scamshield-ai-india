# ScamShield AI: Phase 1 Step-by-Step Guide

Dec 7, 2026 · @Sana

## Overview

At the end of Phase 1 you will have a frozen, hand-checked eval set of about 460 items (400 messages and 60 links), a training set of several thousand labelled messages, and a first score from a rules-only detector. Plan for about 20 hours over two weeks. Most of that time goes on collecting and checking real messages, not on code.

All the code is written and tested for you in the starter kit, **scamshield-ai-phase1.zip**, which is attached in the chat. Each step below tells you which file does what, the exact command to run, and how to check that it worked before you move on.

| Step | What you do | Time | You get |
| --- | --- | --- | --- |
| 1 | Install tools, set up the repo | 1 h | A project that runs on your laptop and is on GitHub |
| 2 | Create free accounts | 30 min | A Groq API key in `.env` |
| 3 | Learn the data format | 30 min | Passing tests |
| 4 | Download public datasets | 30 min | About 20,000 records from UCI and Hugging Face |
| 5 | Collect real scams and hard negatives | 8 to 10 h, spread over the two weeks | 400 or more real messages, checked by you |
| 6 | Generate Hinglish and Hindi samples | 2 h, mostly waiting | About 2,500 synthetic messages |
| 7 | Collect links | 30 min | Phishing and legit links |
| 8 | Build and freeze the eval set | 3 to 4 h of checking | eval\_set.jsonl, train.jsonl, val.jsonl |
| 9 | Run the rules baseline | 30 min | Your first metrics report |

Two changes since the main plan, from checks made today:

- **Groq has retired Llama 3.3 70B from the free tier**, so the guide uses `openai/gpt-oss-120b`, which Groq recommends as the replacement ([Groq deprecations](https://console.groq.com/docs/deprecations)).
- **The public Indian datasets come from Hugging Face instead of Kaggle.** That means no Kaggle API key is needed. The two datasets are [Indian Cyber Scam PhoneCall Hinglish](https://huggingface.co/datasets/ysangam/Indian_Cyber_Scam_PhoneCall_Hinglish_Dataset) and [ScamShield-IN](https://huggingface.co/datasets/haxrits/ScamShield-IN).

The 40 voice clips in the eval set are added in Phase 4, when the speech pipeline exists.

## Step 1: Install tools and set up the repo

You need four free tools: Python 3.11 or newer, Git, VS Code and a GitHub account.

1. Install **Python 3.12** from python.org. On Windows, tick "Add python.exe to PATH" on the first installer screen.
2. Install **Git** from git-scm.com, using the default options.
3. Install **VS Code** from code.visualstudio.com, then add its "Python" extension.
4. Unzip **scamshield-ai-phase1.zip** into a folder you will keep, for example `Documents/projects/`. You will get a `scamshield-ai` folder.
5. In VS Code, choose File, then Open Folder, and pick `scamshield-ai`. Open a terminal with Terminal, then New Terminal.
6. Create a virtual environment. This is a private copy of Python for this project, so packages don't clash with anything else.

On Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

On Mac or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

If PowerShell says scripts are disabled, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then try again.

7. Put the project on GitHub. On github.com, create a new **public** repository called `scamshield-ai-india` with no README. The "india" helps people find it among other ScamShield projects. Then run:

```bash
git init
git add .
git commit -m "Phase 1 starter kit"
git branch -M main
git remote add origin https://github.com/<your-username>/scamshield-ai-india.git
git push -u origin main
```

What each folder is for:

| Folder | Holds | In Git? |
| --- | --- | --- |
| `ml/src/` | All Phase 1 scripts | Yes |
| `eval/` | The eval script, and later the frozen eval set and reports | Yes |
| `data/manual/` | CSV files you fill in by hand | Templates only; your `private_*.csv` files stay on your laptop |
| `data/raw/`, `data/interim/`, `data/processed/` | Downloaded and generated data | No, it is too big; it goes to the Hugging Face Hub later |
| `tests/` | Small automatic checks | Yes |

**Check it worked:** the terminal prompt starts with `(.venv)`, `python --version` shows 3.11 or newer, and your repo page on GitHub shows the files.

## Step 2: Create free accounts and keys

Phase 1 needs only two accounts. You can set up the others (Neon, Render, Vercel, Google Cloud) in Phase 3, when you first use them.

1. **Groq** (for generating synthetic messages): sign up at console.groq.com with Google or GitHub. No card is needed. Go to API Keys, choose Create API Key, and copy the key. It is shown only once.
2. **Hugging Face** (where your datasets and models will live): sign up at huggingface.co. You don't need a token yet, because the public datasets download without one.
3. Copy `.env.example` to a new file called `.env` in the repo root, and paste your key:

```text
GROQ_API_KEY=gsk_your_real_key_here
```

`.env` is listed in `.gitignore`, so Git will never upload it. Never paste the key into a code file or a chat.

**Check it worked:** run `git status`. `.env` must **not** appear in the list. If it does, stop and check that `.gitignore` is in the repo root.

## Step 3: The data format and shared cleaning code

Every message from every source is turned into the same format, so later steps never have to care where it came from. Each record is one line of JSON in a `.jsonl` file:

```json
{"id": "manual-217614ba1d63", "text": "Aapka KYC pending hai, account band ho jayega, OTP bataiye", "label": "scam", "scam_type": "bank_kyc", "lang": "hinglish", "tactics": ["fear", "urgency"], "origin": "real", "source": "manual:collected", "channel": "sms"}
```

| Field | Allowed values |
| --- | --- |
| label | scam, legit |
| scam\_type | bank\_kyc, electricity, customer\_care, investment, job, other\_scam, or none for legit |
| lang | en, hi (Devanagari), hinglish (Hindi in English letters) |
| tactics | any of urgency, fear, authority, greed |
| origin | real or synthetic; the eval set must be at least 70% real |
| channel | sms, whatsapp, call\_transcript, email, other |

Three files do this work. Open each one and read it; they are short and commented.

- `ml/src/schema.py` lists the allowed values, and `validate()` returns the problems with a record.
- `ml/src/textutils.py` does the cleaning:
  - `clean_text()` tidies spaces and Unicode.
  - `mask_pii()` replaces phone numbers, emails, UPI IDs and account numbers with `<PHONE>`, `<EMAIL>`, `<UPI>` and `<NUMBER>`, so no one's personal data ends up in your dataset.
  - `detect_lang()` tells Hindi, Hinglish and English apart with simple rules.
  - `norm_key()` makes a loose fingerprint, so two messages that differ only in numbers or links count as duplicates.
- `ml/src/io_utils.py` reads and writes `.jsonl` files.

Run the tests:

```bash
python -m pytest -q
```

**Check it worked:** you see `7 passed`. If an import error appears, make sure you are in the `scamshield-ai` folder and `(.venv)` is active.

Try it yourself in a Python shell (`python`) to see the cleaning in action:

```python
from ml.src.textutils import mask_pii, detect_lang
mask_pii("Call 9876543210, pay to refund@ybl")   # 'Call <PHONE>, pay to <UPI>'
detect_lang("Aaj raat bijli kat jayegi")          # 'hinglish'
```

## Step 4: Download the public datasets

Two commands download three datasets and convert them to the schema.

```bash
python -m ml.src.ingest_uci
python -m ml.src.ingest_hf
```

| Dataset | Rows | How the script treats it |
| --- | --- | --- |
| [UCI SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) | 5,574 | English spam becomes `other_scam`. Used for training only, never in the eval set, because it is not Indian |
| [Indian Cyber Scam PhoneCall Hinglish](https://huggingface.co/datasets/ysangam/Indian_Cyber_Scam_PhoneCall_Hinglish_Dataset) (Apache-2.0) | about 10,000 | Hinglish call transcripts. Marked `synthetic`, because the rows look generated |
| [ScamShield-IN](https://huggingface.co/datasets/haxrits/ScamShield-IN) (OpenRAIL) | about 8,000 | Indian SMS marked fraud or legit. Marked `real`, but its labels are noisy, so every item from it that reaches the eval set gets checked by you in Step 8 |

The Hugging Face script maps each dataset's own category names to your scam types through `TYPE_MAP` at the top of `ingest_hf.py`. Anything it doesn't recognise becomes `other_scam`. Digital arrest calls are in the Hinglish set; they stay as `other_scam` training data, which still helps the model learn what scams sound like.

**Check it worked:** each script prints how many records it wrote, and `data/interim/` now has `uci.jsonl`, `hf_ysangam.jsonl` and `hf_scamshield_in.jsonl`. Open one in VS Code and look at 10 random lines. Are the labels right? Is personal data masked?

Then count what you have per scam type:

```bash
python -m ml.src.stats
```

Expect almost nothing for electricity, customer\_care, job and investment. That is normal, and it is exactly why Steps 5 and 6 exist.

If a download fails, run it again; it is safe to re-run. If Hugging Face asks you to log in, run `huggingface-cli login` and paste a read token from your Hugging Face settings.

## Step 5: Collect real scams and hard negatives

This is the most important step for accuracy and the one no script can do for you. Spread it over the two weeks, about an hour a day.

Aim for these numbers of **real** messages. The eval set needs most of them, so you can't have too many.

| Type | Target (real) | Where to find them |
| --- | --- | --- |
| Bank and KYC | 80 | Your own and family inboxes, RBI and bank fraud-awareness pages, news articles quoting the SMS |
| Electricity bill | 60 | Warnings from state power companies (BESCOM, MSEDCL, TPDDL and others), news reports, family WhatsApp forwards |
| Fake customer care | 60 | News stories about AnyDesk refund frauds, Reddit posts in r/india and r/LegalAdviceIndia, PIB Fact Check posts on X |
| Investment groups | 60 | Your own WhatsApp invites, r/IndianStreetBets and r/IndiaInvestments posts, SEBI investor alerts |
| Fake job calls | 60 | Part-time job WhatsApp messages (very common), "press 1" call recordings people post online, news reports |
| Hard negatives (real legit) | 300 | Your own SMS inbox: OTPs, bank alerts, bills, delivery updates, job portal alerts, offers |

### 5a. Ask family and friends

Send this to 10 to 15 people, including older relatives, because they receive the most scams:

> I'm building a free app that detects scam messages for my portfolio. Could you forward me any suspicious SMS or WhatsApp messages you've received, as text or screenshots? Please cover up any names or numbers that are yours.

Type out the text from screenshots for now. OCR comes in Phase 4.

### 5b. Export your own inbox (Android)

1. Install **SMS Backup & Restore** (by SyncTech) from the Play Store and back up messages only to a local file.
2. Copy the `.xml` file to your laptop.
3. Run:

```bash
python -m ml.src.import_sms_backup path/to/sms-backup.xml
```

This writes `data/manual/private_inbox.csv`. The script keeps only messages from business senders such as `VM-SBIINB`, skips personal chats, and masks numbers. Git ignores any file that starts with `private_`.

On an iPhone there is no easy export, so copy 100 or more business messages into the CSV by hand.

### 5c. Fill in the CSV

Copy `data/manual/collected_template.csv` to `data/manual/collected.csv` and open it in Excel or Google Sheets. In Excel, save it as "CSV UTF-8" so Hindi text survives. Add one row per message:

| Column | What to write |
| --- | --- |
| text | The message exactly as received. Replace real names with "Rahul" or similar |
| label | scam or legit |
| scam\_type | bank\_kyc, electricity, customer\_care, investment, job, other\_scam; or none for legit |
| tactics | urgency, fear, authority, greed, separated by `;` (e.g. `urgency;fear`) |
| channel | sms, whatsapp, call\_transcript, email, other |
| lang | Leave blank and the script detects it, or write en, hi or hinglish |
| where\_found | A short note, e.g. "PIB Fact Check post 3 Dec" or "Mausi WhatsApp" |

Label `private_inbox.csv` the same way. Most of those rows are legit hard negatives.

How to label tactics:

- **urgency**: a deadline or "right now" ("tonight", "within 24 hours", "turant")
- **fear**: a threat (blocked, power cut, police, penalty)
- **authority**: pretends to be a bank, RBI, government, officer or company
- **greed**: promises money (prize, returns, salary, refund)

Stay safe while collecting. Never click links or call numbers in scam messages, and never reply to scammers.

### 5d. Convert and check

```bash
python -m ml.src.ingest_manual
```

**Check it worked:** the script prints how many good rows each CSV has. Any problem row is printed with its row number, for example `collected.csv row 14: bad scam_type: investmnt`. Fix those rows in the CSV and run the command again, until it reports 0 problems. Run `python -m ml.src.stats` to see your progress against the targets above.

## Step 6: Generate Hinglish and Hindi samples with Groq

Synthetic messages fill the gaps the public data leaves: electricity, customer care, investment and job scams, in Hindi and Hinglish, plus legit look-alikes for each.

`ml/src/generate_synthetic.py` loops over every combination of 5 scam types, scam or legit, and 3 languages (30 combinations). For each one it asks Groq for a batch of messages in a random channel and writing style (short, formal, with typos, with emojis, long). It also asks which tactics each scam uses. The prompts for each scenario are in `SCENARIOS` at the top of the file, so you can read and improve them.

It is safe to stop and re-run. The script appends to its output file and skips messages it already has. When Groq's rate limit is hit, it waits as long as Groq asks and then carries on.

### 6a. Test with 2 calls

```bash
python -m ml.src.generate_synthetic --limit-calls 2
```

**Check it worked:** you see two lines such as `round 1 call 1: job/scam/hinglish/whatsapp +8`, and `data/interim/synthetic_gpt-oss-120b.jsonl` has about 16 lines. Read them. If you see `GROQ_API_KEY missing`, check your `.env` file. A `401` error means the key is wrong.

### 6b. Generate the training set

```bash
python -m ml.src.generate_synthetic --per-combo 8 --rounds 10
```

That is 300 calls and about 2,400 messages. It uses under a third of the free daily limit of 1,000 requests ([Groq limits](https://www.mintlify.com/cheahjs/free-llm-api-resources/providers/free/groq)), and takes 1 to 2 hours. Leave it running.

### 6c. Generate eval items with a different model

The eval set should not be written by the same model as the training data. Otherwise the classifier learns that model's writing style and scores look better than they really are. So generate a small, separate batch with a second model:

```bash
python -m ml.src.generate_synthetic --model openai/gpt-oss-20b --per-combo 6 --rounds 2
```

This writes `synthetic_gpt-oss-20b.jsonl`. In Step 8 you will tell the build script to use this file only for the eval set. If Groq has removed that model by the time you run this, pick another from the [Groq models page](https://console.groq.com/docs/models) and use the same name in Step 8.

### 6d. Quality check (do not skip)

Read 40 random lines from each synthetic file. Delete any line that:

- has the wrong label (a "legit" message that is actually a scam)
- is in the wrong language (Hindi asked for, English produced)
- sounds nothing like a real Indian message
- repeats another message with only the name changed

If more than 1 in 5 lines are bad, improve the wording in `SCENARIOS` and generate again.

**Check it worked:** `python -m ml.src.stats` now shows a few hundred items for every scam type.

## Step 7: Collect phishing and legit links

```bash
python -m ml.src.ingest_links
```

The script takes links from three places:

| Source | Gives | Notes |
| --- | --- | --- |
| [OpenPhish public feed](https://github.com/openphish/public_feed) | Live phishing URLs, updated every 12 hours | Free for non-commercial use, which fits a portfolio project |
| [Tranco top sites list](https://tranco-list.eu/) | Popular real websites | The script keeps only Indian ones: `.in` domains and known Indian brands, from the top 20,000 |
| `data/manual/links.csv` (optional) | Links you add yourself | Copy `links_template.csv`; columns are url, label (phishing or legit), where\_found |

Each link is tagged `india_hint` if it mentions an Indian brand or word such as sbi, paytm, kyc or bescom. Step 8 puts those first in the eval set.

The OpenPhish feed is mostly global brands. To make the link eval more Indian, add 10 to 20 phishing links you find in scam messages from Step 5, and 10 to 20 real Indian login pages (for example `https://onlinesbi.sbi/` or `https://www.incometax.gov.in/`) to `links.csv`.

Treat phishing links as plain text. Never open them in a browser, and never visit them to "check".

**Check it worked:** the script prints something like `Wrote 3,400 links: 600 phishing (40 look India-targeted), 2,800 legit`. Your numbers will differ day to day.

## Step 8: Merge, de-duplicate and freeze the eval set

This is a two-part step: the script proposes an eval set, you check every item by hand, and then the script freezes it and builds the training data from everything else.

### 8a. Propose

```bash
python -m ml.src.build_splits propose --eval-synth-source groq:openai/gpt-oss-20b
```

What the script does:

1. Loads every file in `data/interim/` and removes duplicates using the `norm_key()` fingerprint. When two copies exist, it keeps the real one, and prefers your own manual data.
2. For each slice it picks candidates up to 30% over the quota, so you have spares to reject. It takes real items first, mixes Hinglish, Hindi and English in turn, never uses UCI, and only uses synthetic items from the second model you named.
3. Writes `eval/eval_candidates.csv` (messages) and `eval/eval_links_candidates.csv` (links).

| Slice | Final size |
| --- | --- |
| Bank and KYC | 60 |
| Electricity | 50 |
| Customer care | 50 |
| Investment | 50 |
| Job | 50 |
| Legit hard negatives | 140 |
| Links | 30 phishing + 30 legit |

**Check it worked:** the script prints a line for each slice. If a slice says `NOT ENOUGH`, go back to Step 5 or 6c for that type, then propose again.

### 8b. Review by hand (the most valuable 3 hours of the phase)

Open `eval/eval_candidates.csv` in Excel or Google Sheets. For every row:

- Read the text. Is the `label` right? Is the `scam_type` right? Fix it in place if not.
- Are the `tactics` right? Fix them, separated by `;`.
- If the message is junk, unclear, in the wrong language or a near-copy of another row, set `keep` to `no`.
- Use the `note` column for anything odd.

Then do the same for `eval/eval_links_candidates.csv`. Save both as CSV UTF-8.

The eval set is your ground truth, and every metric you will ever quote comes from it. One wrong label here costs more than a hundred wrong labels in training data.

### 8c. Freeze

```bash
python -m ml.src.build_splits freeze --eval-synth-source groq:openai/gpt-oss-20b
```

What the script does:

1. Takes rows marked `keep = yes`, up to each slice's quota, checks them against the schema, and writes `eval/eval_set.jsonl` and `eval/eval_links.jsonl`.
2. Builds training data from everything else. It removes any message that is 90% or more similar to an eval item, so the model can't "memorise the answers". It also leaves out the second model's file completely.
3. Splits the rest 90/10 into `data/processed/train.jsonl` and `val.jsonl`, keeping the same mix of scam types in both.
4. Writes `eval/FROZEN.txt` with a fingerprint (SHA-256) of the eval files. If anyone changes them, the fingerprint changes.

**Check it worked:** the script ends with a summary like this:

```text
Eval set: 400 texts (74% real), 60 links
  by slice: {'bank_kyc': 60, 'electricity': 50, ...}
  by lang:  {'hinglish': 140, 'hi': 110, 'en': 150}
Train: 18,500   Val: 2,000
```

The real share must be 70% or higher. If it is lower, collect more real messages, re-run propose and review again.

Commit the frozen eval set to Git, but not the training data:

```bash
git add eval/eval_set.jsonl eval/eval_links.jsonl eval/FROZEN.txt
git commit -m "Freeze eval set v1"
git push
```

If your eval set includes messages from your own inbox, make the GitHub repo private until you have read through those rows once more. The masking catches numbers, but not every name or address.

## Step 9: Run the rules-only baseline

The baseline is the score to beat. When MuRIL arrives in Phase 2, you will be able to say "the model raised detection from X% to Y%", which is far more convincing in an interview than a single number.

`ml/src/rules_baseline.py` has two detectors:

- `score_text()` adds up weights for red flags (screen-share apps, `.apk` links, OTP requests, power-cut threats, job fees, "press 1", guaranteed returns and more) and for the four tactics. It subtracts a little for safe signs such as "do not share your OTP". A score of 0.5 or more means scam, and keywords give a best guess at the scam type.
- `score_url()` checks a link for an IP address, cheap domains like `.xyz`, many hyphens or subdomains, bait words like "kyc" or "verify", `.apk` files, and a brand name on the wrong domain (for example "sbi" in `sbi-kyc-update.xyz`).

Run the eval:

```bash
python -m eval.run_eval --predictor rules
```

The script prints a table and saves `eval/reports/<date>_rules.md` and `.json`. The report includes:

| Metric | Meaning |
| --- | --- |
| Detection rate | Share of scams caught (recall) |
| False-alarm rate | Share of legit messages wrongly flagged |
| Precision | Of everything flagged, the share that really was a scam |
| Scam type correct | Of caught scams, the share given the right type |
| Detection by type and language | Where the detector is weak |
| Link detection and false-alarm rate | The same, for the 60 links |
| Latency p50 and p95 | Typical and slowest time per message |
| First 15 errors | Missed scams and false alarms, to learn from |

**Check it worked:** the report file exists, and every slice has a number. The baseline is often weak on Hinglish and on scams with no obvious keyword, so a detection rate well below the 95% target is expected and fine.

Important: don't tweak the rules to fix eval errors one by one. That is "training on the test" and makes your numbers dishonest. If you want to improve the rules, look at mistakes on `data/processed/val.jsonl` instead.

Commit the report:

```bash
git add eval/reports
git commit -m "Rules baseline on eval v1"
git push
```

## Phase 1 done checklist

Tick these off. When every box is ticked, Phase 1 is finished and you are ready to train MuRIL in Phase 2.

- [ ] Repo on GitHub, `.venv` working, `python -m pytest -q` shows 7 passed
- [ ] `.env` holds the Groq key and is not tracked by Git
- [ ] UCI and both Hugging Face datasets in `data/interim/`
- [ ] At least 400 real messages collected and labelled, with 0 problems from `ingest_manual`
- [ ] At least 300 real hard negatives (OTPs, bills, alerts, job portal messages)
- [ ] About 2,400 synthetic messages from gpt-oss-120b, spot-checked
- [ ] A separate eval batch from a second model
- [ ] Links collected, including some Indian phishing and Indian login pages
- [ ] `eval_candidates.csv` reviewed row by row
- [ ] Eval set frozen: 400 texts, at least 70% real, 60 links, fingerprint in `FROZEN.txt`
- [ ] `train.jsonl` and `val.jsonl` built
- [ ] Rules baseline report committed

If you get stuck on a step, send me the exact command and the full error message, and I'll help you fix it.
