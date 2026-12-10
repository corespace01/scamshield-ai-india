# ScamShield AI: Zero-Cost Build Plan

Dec 5, 2026 · @Sana

## Summary

ScamShield AI can be built and hosted for ₹0 in about 10 weeks, with accuracy that matches a paid stack on the five target scam types. The trick is to put most of the accuracy in a fine-tuned model you own (trained free on Kaggle or Colab) plus hard rules and data, and use free LLM tiers only for the final explanation, not as the main detector.

What it does: a user pastes an SMS or WhatsApp message, uploads a screenshot, shares a link, uploads a call recording, or turns on live call mode. ScamShield AI says Safe, Suspicious or Scam, highlights the manipulation tactics (urgency, fear, authority, greed) in colour, and tells them what to do next (call 1930, report on cybercrime.gov.in).

Scam types covered:

1. Fake bank or KYC calls and SMS (account blocked, update PAN or KYC)
2. Electricity bill disconnection scams
3. Fake customer care, including screen-share apps like AnyDesk
4. Investment and trading groups (WhatsApp or Telegram stock tips)
5. Fake job interview calls (robocall "press 1", registration fees, OTP requests)

Languages: English, Hindi (Devanagari) and Hinglish (Hindi written in English letters).

The honest trade-off: free LLM tiers have rate limits and are slightly weaker than top paid models at nuanced reasoning. You compensate with a strong fine-tuned classifier, rules for known red flags, retrieval of similar known scams, and a fixed eval set that proves the numbers. The Accuracy section explains exactly how.

## Architecture

Every input, whatever its type, is turned into text and goes through the same path, so one pipeline serves all five scam types.

&#91;embedded content: ScamShield AI request flow · 4 inputs, 4 agents, 1 judge\]

The classifier and rules handle most messages on their own; the free LLM is only asked when signals disagree, which keeps the app inside the free quota.

## Free tech stack

Every component below costs ₹0 and needs no credit card. Limits were checked on 5 Dec 2026 and change often, so re-check each one on the day you sign up.

| Component | Free choice | Why this one | Limit to know |
| --- | --- | --- | --- |
| Fast first-check classifier | Fine-tuned [MuRIL](https://huggingface.co/google/muril-base-cased) (Google's Indian-language BERT), exported to ONNX int8 | Trained on Hindi and transliterated Hinglish, so it handles "aapka account band ho jayega" natively. You own it, so no rate limits | Training needs a GPU: Kaggle gives about 30 GPU hours a week and Colab gives sessions up to 12 hours ([source](https://gpuperhour.com/blog/free-cloud-gpus-and-credits)) |
| Judge and explanation LLM | [Groq](https://www.mintlify.com/cheahjs/free-llm-api-resources/providers/free/groq) free tier, openai/gpt-oss-120b (Llama 3.3 70B left the free tier in August 2026) | Very fast, and Groq does not train on free-tier data, which matters for users' private messages | 1,000 requests a day, 12,000 tokens a minute |
| Backup LLMs | Cerebras free tier, then Gemini Flash ([comparison](https://openrouter.ai/blog/tutorials/free-llm-apis-compared/)) | If Groq is rate-limited, the app falls back instead of failing | Gemini's free tier may use your prompts for training outside the EU, so use it only for generating synthetic data, never real user messages |
| Speech-to-text (uploads, live call) | Whisper Large v3 Turbo on Groq | Best free accuracy on Hindi and Hinglish speech | 2,000 requests a day; a 10-minute call in 5-second chunks is 120 requests |
| Speech-to-text (privacy mode) | faster-whisper "small" int8, running locally | Audio never leaves the device | Slower and a little less accurate than Large v3 |
| OCR for screenshots | Tesseract with Hindi + English language packs | Free, light, and very accurate on clean phone screenshots | Weaker on photos of screens; PaddleOCR is the upgrade if needed |
| Embeddings for similar-scam search | multilingual-e5-small (384 dimensions) | Small, free, works across Hindi, Hinglish and English | Runs on CPU in about 20 ms per message |
| Vector database | [Neon](https://neon.com/guides/neon-vs-supabase-free-plan) Postgres with pgvector | Never pauses: it scales to zero after 5 idle minutes and wakes in under a second | 1 GB storage per project, 100 compute hours a month |
| Link checks | Google Safe Browsing API, RDAP lookup for domain age, URLhaus and OpenPhish feeds, rapidfuzz for lookalike domains | All free; Safe Browsing is free for non-commercial use, which a portfolio project is ([source](https://developers.google.com/safe-browsing/v4/usage-limits)) | Safe Browsing has a default daily quota you can see in the Google Cloud console |
| ML model hosting | Hugging Face Space (Gradio) | Hosts the classifier, embeddings, OCR and local Whisper in one place, with 16 GB RAM on CPU Basic ([source](https://huggingface.co/docs/hub/en/spaces-overview)) | Free Spaces sleep when idle. Hugging Face now lists Gradio and Docker Spaces under paid plans, with free accounts allowed up to 2 Gradio Spaces on ZeroGPU ([pricing](https://huggingface.co/pricing)). Confirm on sign-up; Render is the fallback |
| API backend (agents, orchestration) | FastAPI on [Render](https://render.com/docs/free) free web service | Simple deploys from GitHub, 750 free hours a month | Spins down after 15 idle minutes and takes about a minute to wake |
| Frontend | Next.js on Vercel Hobby | Free, fast, and the standard for portfolio sites | Hobby plan is for non-commercial use |
| Heatmap | Leaflet + an open India states GeoJSON | No paid map key needed | None |
| Experiment tracking | MLflow (local, or Databricks Free Edition) | Shows off your Databricks certification in a real workflow | Check that Databricks Free Edition is still offered when you start |
| CI and eval | GitHub Actions on a public repo | Unlimited free minutes for public repos | Keep LLM calls in CI small to protect the Groq daily quota |
| Privacy mode LLM | Ollama with Qwen 2.5 3B or Llama 3.2 3B, plus the ONNX classifier in the browser via Transformers.js | Runs fully on a laptop; export to OpenVINO for an Intel benchmark | Smaller models explain less well, so privacy mode leans more on the classifier and rules |

Azure for Students is dropped from this plan. It gives USD 100 with no card, but it is only for full-time university students ([source](https://azure.microsoft.com/en-in/free/students/)), and you are working at TCS. If you are enrolled somewhere, it becomes a good optional host.

## Accuracy without spending

Accuracy will not drop if the LLM is the last word, not the only word. Paid GPT-class models are better at subtle reasoning, but scam detection is mostly about known patterns, and a fine-tuned model plus rules catches those better than any general LLM.

Where free costs you something, and how to make up for it:

| Free-stack weakness | What it could cost | How you compensate |
| --- | --- | --- |
| Free LLM is a bit weaker than top paid models | Misses on cleverly worded, new scams | The fine-tuned MuRIL classifier does the main detection; the LLM only judges uncertain cases and writes the explanation |
| 1,000 Groq requests a day | App stalls under heavy use | Call the LLM only when the classifier score is uncertain (roughly 0.3 to 0.8) or for the final explanation; cache answers by message hash; fall back to Cerebras, then a rules-only verdict |
| Small local model in privacy mode | Weaker explanations | Use the same classifier and rules on-device, and show tactic highlights from the rules lexicon instead of LLM text |
| Free hosting sleeps | First request takes up to a minute | Show a "waking up" screen, and wake both services a few minutes before any interview or demo |
| Local Whisper small on CPU | More word errors in noisy audio | Use Groq Whisper Large v3 Turbo by default; local only when the user turns on privacy mode |
| Synthetic Hinglish data can be too clean | Model learns the generator's style, not real scams | Keep at least 70% of the eval set real, and generate training data with a different model than the one used for eval items |

Five things that actually drive accuracy here, in order:

1. **Hard negatives.** Real bank OTP SMS, real electricity bill reminders and real Naukri job alerts look like scams. Collect at least 300 of these, or the false-alarm rate will be high.
2. **Red-flag rules.** Some signals are near-certain: screen-share app names (AnyDesk, TeamViewer, RustDesk), ".apk" links, UPI "collect" requests, "press 1" robocall wording, fees to get a job. Rules catch these with no model at all.
3. **Similar-scam retrieval.** pgvector finds the closest known scams and gives the judge real examples, which cuts LLM mistakes.
4. **Calibrated thresholds.** Pick the Scam and Suspicious cut-offs on a validation set so the false-alarm rate stays under target.
5. **A fixed eval set in CI.** Every change re-runs the same \~500 items, so you can prove accuracy did not drop.

## Folder structure

One GitHub repo (a monorepo) with four deployable parts: the web app, the API, the ML service and the on-device kit. Data and models live on the Hugging Face Hub, not in Git.

```text
scamshield-ai/
├── README.md                  # live link, video, diagram, metrics table
├── CLAUDE.md                  # project notes for Claude Code in VS Code
├── requirements.txt
├── tests/                     # pytest checks for the shared code
├── LICENSE
├── .env.example               # GROQ_API_KEY, CEREBRAS_API_KEY, NEON_URL, SAFE_BROWSING_KEY, ML_SERVICE_URL
├── docker-compose.yml         # run everything locally with one command
├── .github/workflows/
│   ├── ci.yml                 # lint + unit tests on every push
│   ├── eval.yml               # runs the 500-item eval, posts metrics on the PR
│   └── deploy.yml             # pushes ML service to Hugging Face on merge
│
├── apps/
│   ├── web/                   # Next.js frontend (Vercel)
│   │   ├── app/
│   │   │   ├── page.tsx           # home: paste text, upload, link
│   │   │   ├── check/             # result page with colour highlights
│   │   │   ├── live-call/         # live call guardian
│   │   │   ├── heatmap/           # India scam heatmap
│   │   │   └── metrics/           # public metrics dashboard
│   │   ├── components/            # HighlightedMessage, VerdictCard, NextSteps, LangToggle
│   │   ├── lib/                   # api client, mic streaming
│   │   └── public/india-states.geojson
│   │
│   └── api/                   # FastAPI orchestrator (Render)
│       ├── main.py
│       ├── routers/               # text.py, image.py, link.py, audio.py, live.py (WebSocket), reports.py
│       ├── agents/
│       │   ├── language_agent.py  # detects Hindi/Hinglish/English, normalises text
│       │   ├── link_agent.py      # domain age, lookalikes, Safe Browsing, feeds
│       │   ├── pattern_agent.py   # pgvector similar-scam search
│       │   ├── rules_agent.py     # red-flag rules and tactic lexicon
│       │   └── judge_agent.py     # combines signals, calls LLM only if needed
│       ├── llm/                   # provider.py with Groq → Cerebras → rules-only fallback, cache.py
│       ├── prompts/               # judge.md, explain_hi.md, explain_en.md
│       ├── rules/                 # red_flags.yaml, tactics_lexicon.yaml, brand_domains.yaml
│       ├── db/                    # models.py, migrations/ (pgvector tables)
│       └── tests/
│
├── services/
│   └── ml/                    # Hugging Face Space: classifier, embeddings, OCR, local Whisper
│       ├── app.py                 # Gradio app exposing /classify, /embed, /ocr, /transcribe
│       ├── classifier.py          # loads ONNX int8 MuRIL
│       ├── ocr.py                 # Tesseract hin+eng with image clean-up
│       ├── asr.py                 # faster-whisper small
│       └── requirements.txt
│
├── ondevice/                  # privacy mode (Intel/Qualcomm angle)
│   ├── browser/               # Transformers.js classifier, runs in the browser
│   ├── desktop/               # Ollama + local Whisper CLI demo
│   └── benchmarks/            # ONNX vs OpenVINO latency on Intel CPU, results.md
│
├── ml/                        # training and data work (Kaggle/Colab notebooks)
│   ├── notebooks/
│   │   ├── 01_collect_and_clean.ipynb
│   │   ├── 02_generate_hinglish.ipynb
│   │   ├── 03_train_muril.ipynb
│   │   ├── 04_export_onnx.ipynb
│   │   └── 05_tts_call_scripts.ipynb
│   ├── src/                   # Phase 1 scripts: schema, textutils, ingest_*, generate_synthetic,
│   │                          #   build_splits, rules_baseline, stats
│   └── configs/               # train.yaml (labels, epochs, thresholds)
│
├── data/                      # small files only; big data on the Hugging Face Hub
│   ├── schema.md              # columns: text, lang, label, scam_type, tactics, source
│   ├── seed_scams.jsonl       # known scams loaded into pgvector
│   └── README.md              # sources and licences
│
├── eval/
│   ├── eval_set.jsonl         # fixed ~500 items, never trained on
│   ├── run_eval.py            # detection rate, false-alarm rate, latency, per type and language
│   └── reports/               # one markdown report per run
│
└── docs/
    ├── architecture.png
    ├── model_card.md
    ├── privacy.md
    └── demo_script.md         # the 90-second video script
```

## Phases and milestones

Ten weeks at about 10 to 12 hours a week. Each phase ends with something you can show, so even a half-finished project is presentable.

### Phase 1: Data and eval set (weeks 1 to 2)

Milestone: a frozen 500-item eval set and a labelled training set of at least 6,000 messages.

- [ ] Create the repo with the folder structure, and accounts on Groq, Neon, Hugging Face, Render, Vercel and Google Cloud (Safe Browsing key)
- [ ] Download UCI SMS Spam and the Indian scam sets from Hugging Face; clean and relabel into the schema
- [ ] Collect real scams and hard negatives (see the Data section)
- [ ] Generate Hinglish and Hindi scam and legit samples with Groq
- [ ] Freeze the eval set and write `run_eval.py` with a rules-only baseline

### Phase 2: Classifier (week 3)

Milestone: a MuRIL model on the Hugging Face Hub that beats the rules baseline on the eval set.

- [ ] Fine-tune MuRIL on Kaggle for two heads: scam vs legit, and scam type
- [ ] Log runs in MLflow; pick thresholds on the validation split
- [ ] Export to ONNX int8 and check accuracy drops by under 1 point

### Phase 3: Agents and API (weeks 4 to 5)

Milestone: `POST /check/text` and `POST /check/link` return a verdict, scam type, highlighted tactics and next steps.

- [ ] Rules agent: red-flag YAML and the tactic lexicon (urgency, fear, authority, greed) in English, Hindi and Hinglish
- [ ] Link agent: RDAP domain age, lookalike check against Indian bank and brand domains, Safe Browsing, URLhaus and OpenPhish
- [ ] Pattern agent: load seed scams into Neon pgvector; top-5 similar search
- [ ] Judge agent: weighted score, LLM only when uncertain, Groq → Cerebras → rules-only fallback, cache
- [ ] Deploy the ML service to Hugging Face and the API to Render

### Phase 4: Screenshots and voice (week 6)

Milestone: a screenshot and a 2-minute call recording each get a correct verdict.

- [ ] OCR with Tesseract hin+eng plus image clean-up
- [ ] Audio upload through Groq Whisper, then the same text pipeline
- [ ] Robocall checks: "press 1", registration fee, OTP request

### Phase 5: Frontend and live call guardian (weeks 7 to 8)

Milestone: a live public site where a demo call triggers a mid-call warning.

- [ ] Home page with tabs for text, screenshot, link and audio
- [ ] Colour-coded highlighted message and the next-steps card (1930, cybercrime.gov.in)
- [ ] Live call mode: mic audio in 5-second chunks over a WebSocket, rolling transcript, warning banner when the score crosses the threshold
- [ ] Heatmap: optional state field on reports, Leaflet map, demo data clearly labelled
- [ ] Hindi and English interface toggle

### Phase 6: Privacy mode and metrics (week 9)

Milestone: an offline demo plus a published metrics dashboard.

- [ ] Classifier in the browser with Transformers.js; Ollama for local explanations
- [ ] ONNX vs OpenVINO latency benchmark on an Intel laptop CPU
- [ ] `eval.yml` posts detection rate, false-alarm rate and p95 latency on every PR

### Phase 7: Polish and launch (week 10)

Milestone: README, video and LinkedIn post live.

- [ ] Architecture diagram, model card, privacy note
- [ ] Record the 90-second video
- [ ] Fix the five worst eval errors and re-run
- [ ] Post on LinkedIn and pin the repo

## Data and evaluation plan

Train on many sources, but judge yourself on one fixed, mostly real eval set that the model never sees in training.

### Training data sources

| Source | What it gives | Rough size | Notes |
| --- | --- | --- | --- |
| UCI SMS Spam Collection | English spam vs ham | 5,574 | Generic spam, not Indian scams; useful for English basics |
| Kaggle Indian SMS fraud sets | Indian bank, KYC and prize SMS | 1,000 to 10,000 depending on set | Check each licence; remove duplicates |
| Self-collected real messages | Your phone, family and friend WhatsApp forwards, RBI and TRAI advisories, news reports, Reddit posts | Aim for 400+ | Remove names and numbers before saving |
| Hard negatives | Real OTP SMS, real bill reminders, real job alerts, real bank offers | Aim for 300+ | The single biggest lever on false alarms |
| LLM-generated Hinglish and Hindi | All five scam types plus legit look-alikes, in varied styles and typos | 2,000 to 3,000 | Generate with Groq gpt-oss-120b; vary sender, tone and spelling |
| PhishTank, OpenPhish, URLhaus | Known phishing and malware URLs | Thousands | For the link agent, not the text model |
| Tranco top list (Indian sites filtered) | Known-good domains | Top 10,000 | Negatives for the link agent |
| TTS call scripts | Spoken scam and legit calls | 100+ clips | Use AI4Bharat Indic Parler-TTS, downsample to 8 kHz and add noise to sound like a phone line; also record a few with friends |

Labels for every item: `label` (scam or legit), `scam_type` (bank\_kyc, electricity, customer\_care, investment, job, other\_scam, none), `lang` (en, hi, hinglish), `tactics` (urgency, fear, authority, greed) and `source`.

### The fixed eval set (\~500 items)

| Slice | Items | Mix |
| --- | --- | --- |
| Bank and KYC | 60 | Real-first, 1/3 English, 1/3 Hindi, 1/3 Hinglish |
| Electricity bill | 50 | Same language split |
| Fake customer care | 50 | Includes screen-share app requests |
| Investment and trading groups | 50 | WhatsApp and Telegram style |
| Fake job interview calls | 50 | Robocall transcripts, fees, OTP asks |
| Legit hard negatives | 140 | OTPs, bills, job alerts, bank offers |
| Links | 60 | 30 phishing, 30 legit |
| Voice clips | 40 | 20 scam, 20 legit, phone-quality audio |

At least 70% of items are real. Synthetic items come from a different model than the training data generator.

### Metrics and targets

These are targets to aim for, not results yet. Report the real numbers you get, even if lower.

| Metric | Meaning | Target |
| --- | --- | --- |
| Detection rate (recall on scams) | Share of scams caught | 95% or higher |
| False-alarm rate | Share of legit messages wrongly flagged | 3% or lower |
| Per-type detection | Recall for each of the five scam types | 90% or higher each |
| Hinglish detection | Recall on Hinglish slice only | Within 3 points of English |
| p95 latency, text | Time to verdict when the service is awake | Under 1.5 s |
| Live call warning time | Seconds from the first red flag to the warning | Under 10 s |

### How the eval runs

1. `eval.yml` runs on every pull request: classifier, rules and link agent on all 500 items (no LLM calls, so it is fast and free).
2. A weekly scheduled run includes the LLM judge (about 150 calls for the uncertain items, well inside the daily quota).
3. Results are written to `eval/reports/` and posted as a PR comment, and the build fails if detection or false-alarm rate gets worse by more than 1 point.

## Deployment

Three free hosts, each doing what its free tier is best at, all deployed automatically from GitHub.

| Part | Host | How it deploys | Secrets to set |
| --- | --- | --- | --- |
| Web app (`apps/web`) | Vercel Hobby | Connect the repo, set root to `apps/web`; every push to `main` deploys | `NEXT_PUBLIC_API_URL` |
| API (`apps/api`) | Render free web service | Connect the repo, root `apps/api`, start command `uvicorn main:app` | `GROQ_API_KEY`, `CEREBRAS_API_KEY`, `NEON_URL`, `SAFE_BROWSING_KEY`, `ML_SERVICE_URL` |
| ML service (`services/ml`) | Hugging Face Space (Gradio) | `deploy.yml` pushes the folder to the Space on merge | `HF_TOKEN` in GitHub secrets |
| Database | Neon Postgres + pgvector | Run migrations once from your laptop | Connection string in Render |
| Models and datasets | Hugging Face Hub | Upload from the Kaggle notebook | `HF_TOKEN` in Kaggle secrets |

If Hugging Face will not let a free account create the Gradio Space, move the ML service onto Render as a second free service. Render's free instance has far less memory than a Space, so use the ONNX int8 classifier and skip local Whisper there (Groq handles speech).

Before every demo or interview:

1. Open the site and the API health URL 5 minutes early so both wake up.
2. Check the Groq console for remaining daily requests.
3. Have the 90-second video ready as a backup in case a free host is down.

Never commit keys. Keep them in `.env` locally (listed in `.gitignore`) and in each host's secret settings.

## Demo and README checklist

A recruiter spends under a minute on a repo, so the top of the README must show the product, the proof and the architecture before any setup steps.

### README, top to bottom

- [ ] One-line pitch: "ScamShield AI catches Indian phone, SMS and WhatsApp scams in English, Hindi and Hinglish, even mid-call."
- [ ] Live link and a GIF of the colour-highlighted result
- [ ] 90-second video link
- [ ] Metrics table from the latest eval run: detection rate, false-alarm rate, per-type recall, Hinglish recall, p95 latency, with the eval date
- [ ] Architecture diagram
- [ ] "Built for ₹0" section listing the free stack (interviewers like this)
- [ ] Privacy mode section with the ONNX vs OpenVINO benchmark
- [ ] Run it locally: `docker compose up`
- [ ] Model card, data sources and licences, limitations

### 90-second video script

1. 0 to 10 s: the problem in one line, with a real Indian scam SMS on screen
2. 10 to 30 s: paste a Hinglish KYC message; show the verdict, highlighted tactics and next steps
3. 30 to 50 s: live call guardian, a fake job interview robocall triggers a warning mid-call
4. 50 to 65 s: a screenshot and a lookalike bank link, both caught
5. 65 to 80 s: metrics dashboard and the heatmap
6. 80 to 90 s: privacy mode running offline, then the GitHub link

### Talking points by company

- **Ericsson, Cisco, Qualcomm:** live call guardian, robocall detection, phone-quality 8 kHz audio; link it to your 4G/5G work at TCS
- **Intel, Qualcomm:** on-device privacy mode, OpenVINO and ONNX benchmarks
- **Databricks:** data pipeline, MLflow tracking, reproducible eval
- **Oracle, JPMC:** fraud detection, explainable decisions, false-alarm control
- **Accenture, Deloitte, PwC:** a responsible, explainable AI product with a public-good use case and clear metrics
