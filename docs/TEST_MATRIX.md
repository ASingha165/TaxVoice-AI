# TaxVoice AI — Stabilization test matrix

Last updated: 2026-11-28 (Stage 2 Intelligence & Functional Stabilization)

This log distinguishes source changes from executed verification.

## Current regression coverage

| Area | Scenarios | Test location / command | Status |
|---|---|---|---|
| Stage 1 & 2 full backend suite | 105 test cases (tax engine, NLP, 50 extractions, 12 routing queries, API/session, Form 16, PDF export) | `cd backend && python -m pytest -q` | **Passed** (105/105 in 0.88s) |
| NLP dataset & evaluation | 328 training utterances, 105 independent eval utterances, 0 overlap | `python backend/tests/eval_nlp.py` | **Passed** (Accuracy 84.76%, Macro F1 85.72%, Unsupported rejection 100%) |
| Financial entity extraction | 50 scenarios across all 14 profile fields, Indian units, monthly vs annual | `test_50_financial_extraction_scenarios` | **Passed** (50/50) |
| Tax engine matrix | 20+ FY 2024-25 & FY 2025-26 slab, 87A, marginal relief, residency, senior, cap & disclosure scenarios | `test_tax_engine_matrix_scenarios`, `test_high_income_disclosure_and_deduction_caps` | **Passed** |
| Document intelligence | 10 scenarios (valid Form 16 PDF, `.txt`/`.jpg`/`.xlsx`/empty/>4MB rejections, PAN masking, clear) | `test_document_validation_10_scenarios`, `test_form16_pdf_extraction_and_security_limits` | **Passed** |
| Frontend static & JS syntax | 8 HTML pages verified, production build check, `node --check` on `api-client.js`, `app-pages.js`, `server.js` | `cd frontend && npm test && npm run build`; `node --check` | **Passed** |
| Docker Compose config | `docker compose config` | Host environment | **Environment blocked** (`docker` CLI not installed on this Windows host) |
| Browser microphone & SpeechRecognition | Physical microphone & live `SpeechRecognition` / Wispr Flow desktop dictation | Real browser + physical microphone | **Not executed** (requires interactive browser/mic) |
| Production Vercel deployment | Live `https://tax-voice-ai.vercel.app/` health and API smoke tests | Production URL check | **Not executed** in Stage 2 local run (pending Vercel redeploy of Stage 2 commit) |

## Execution record

### 2026-11-28 — Stage 2 Intelligence & Functional Stabilization

- Expanded `backend/app/intent_model.py` to **328** training utterances across 15 intents and created an independent **105**-utterance evaluation set (`backend/tests/nlp_eval_data.py`) with **0** overlap.
- Added grounded `backend/app/tax_knowledge.py` + `docs/KNOWLEDGE_BASE.md` + `docs/NLP_EVALUATION.md`.
- Expanded `extract_financial_updates` in `backend/app/voice_assistant.py` to 14 profile fields (including `basic_salary`, `hra_received`, `other_income`, `section_80ccd_1b`, `home_loan_interest`, `age_bracket`, `is_resident_individual`, `is_metro`, `financial_year`/`assessment_year`), plus simulation delta calculations.
- Stabilized `frontend/public/js/app-pages.js` confirmation mapping for all 14 fields and synced `#mic-perm-text` with `navigator.permissions.query({ name: "microphone" })`.
- Backend (`cd backend && python -m pytest -q`): **105 passed, 0 failed** in `0.88s`.
- Frontend (`cd frontend && npm test && npm run build` + `node --check`): **Passed**.
- Docker (`docker compose config`): **Environment blocked** (`docker` not installed locally).
