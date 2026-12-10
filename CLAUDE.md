# ScamShield AI: notes for Claude Code

## What this is
A portfolio project by Sana (early-career, worked on 4G/5G at TCS, Databricks certified). Explain things plainly.
India-focused scam detector: text/SMS/WhatsApp, screenshots, links, call recordings and a live call mode.
Scam types: bank/KYC, electricity bill, fake customer care (screen-share apps), investment groups, fake job calls.
Languages: English, Hindi, Hinglish. Budget: zero money, so only free tiers and local models.

## Stack (all free)
- Classifier: fine-tuned MuRIL (google/muril-base-cased) on Kaggle, served as ONNX int8
- LLM judge/explanations: Groq free tier, openai/gpt-oss-120b (fallback Cerebras, then rules-only)
- Speech: Groq whisper-large-v3-turbo; local faster-whisper small in privacy mode
- OCR: Tesseract hin+eng. Embeddings: multilingual-e5-small. DB: Neon Postgres + pgvector
- Hosting: Hugging Face Space (ML), Render (FastAPI), Vercel (Next.js). CI: GitHub Actions

## Phases
1 Data and eval set (current) | 2 MuRIL classifier | 3 Agents + API | 4 Screenshots and voice
5 Frontend + live call guardian | 6 Privacy mode + metrics in CI | 7 Polish and launch

## Full docs
Read these first if they exist: docs/plan.md (the full build plan) and docs/phase1_guide.md (the Phase 1 step-by-step guide).

## Rules
- Run scripts from the repo root as modules: `python -m ml.src.<script>`, `python -m eval.run_eval`
- Every record follows ml/src/schema.py. Validate before writing.
- eval/eval_set.jsonl is frozen (see eval/FROZEN.txt). Never edit it or tune rules against it.
- Never commit .env, data/raw, data/interim, data/processed or data/manual/private_*.csv
- Never open phishing URLs. Mask personal data with ml/src/textutils.mask_pii
