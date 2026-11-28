# TaxVoice AI — Stabilization test matrix

Last updated: 2026-11-28 (Stage 3 Final QA & Hackathon Readiness)

This log distinguishes source changes from executed verification.

## Current regression coverage

| Area | Scenarios | Test location / command | Status |
|---|---|---|---|
| Full backend suite (Stages 1–3) | 165 test cases (tax engine, boundaries, 50+ conversational stress sequences, 50 extractions, NLP holdout, API/session, Form 16, PDF export) | `cd backend && python -m pytest -q` | **Passed** (165/165 in 1.08s) |
| NLP Eval & Independent Holdout | 340 train, 105 eval (96.19% acc, 96.33% F1), 75 holdout (94.67% acc, 95.13% F1), 0 overlap, 100% unsupported rejection | `python backend/tests/eval_nlp.py` | **Passed** |
| Live E2E HTTP suite (no `.env`, no API keys) | 8 HTML pages, `/health`, profile CRUD/reset, session isolation, voice query, tax compare, Form 16 PDF upload/confirm, 400 error handling, PDF download | Live `uvicorn` (:8000) + `node server.js` (:3000) | **Passed** |
| Frontend static & JS syntax | 8 HTML pages verified, production build check, `node --check` on `api-client.js`, `app-pages.js`, `server.js` | `cd frontend && npm test && npm run build`; `node --check` | **Passed** |
| Docker Compose config & build | `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`, `.dockerignore` | Host environment | **Environment blocked** (`docker` CLI not installed on this Windows host; static files verified) |
| Physical microphone & Wispr Flow desktop | Real browser + physical microphone + Wispr Flow desktop app | Manual interactive test | **Not executed** (requires physical mic/desktop session) |
