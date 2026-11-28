# TaxVoice AI — Stabilization test matrix

Last updated: 2026-11-28 (Stage 4 Final Release Verification)

This log distinguishes source changes from executed verification.

## Current regression coverage

| Area | Scenarios | Test location / command | Status |
|---|---|---|---|
| Full backend suite (2x regression gate) | 165 test cases run twice consecutively | `cd backend && python -m pytest -q` (run 1 & run 2) | **Passed** (165/165 in 1.08s; 165/165 in 1.09s) |
| NLP Eval & Independent Holdout | 340 train, 105 eval (96.19% acc, 96.33% F1), 75 holdout (94.67% acc, 95.13% F1), 0 overlap, 100% unsupported rejection | `python backend/tests/eval_nlp.py` | **Passed** |
| Live Vercel production (`https://tax-voice-ai.vercel.app/`) | 8 HTML pages (`200`), `/health`, `/api/v1/voice/query` (`tax_year_changes`), `/api/v1/tax/compare`, `/api/v1/reports/pdf` (`2970` bytes `%PDF-`) | Live HTTPS verification | **Passed** |
| Frontend static & JS syntax | 8 HTML pages verified, production build check, `node --check` on `api-client.js`, `app-pages.js`, `server.js` | `cd frontend && npm test && npm run build`; `node --check` | **Passed** |
| Docker Compose build & container startup | `docker --version`, `docker compose version`, `docker info`, `docker compose up --build` | Windows host | **Environment blocked** (`docker` CLI not installed on this Windows host; static Dockerfiles and `nginx.conf` `client_max_body_size 5m` verified) |
| Physical microphone & Wispr Flow desktop | Physical microphone `SpeechRecognition` & Wispr Flow desktop dictation | Real browser + physical mic | **Not executed** (requires physical mic/desktop session) |
