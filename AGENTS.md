# AGENTS.md — AI Coding Agent Guidelines

This file provides instructions for AI coding assistants working in the `TaxVoice-AI` repository.

## Project Structure

- `api/index.py`: Vercel Python Serverless Function entrypoint exposing the FastAPI `app`.
- `frontend/`: Static/Node.js web application serving the 8-page TaxVoice AI interface (`frontend/public/`) and Nginx/Docker assets.
- `backend/`: Python 3.12 FastAPI service (`backend/app/`) implementing the Indian Income Tax calculation engine (`tax_engine.py`), supervised TF-IDF intent classifier (`intent_model.py`), grounded tax knowledge base (`tax_knowledge.py`), conversational voice assistant (`voice_assistant.py`), PyMuPDF Form 16 parser (`document_parser.py`), ReportLab PDF export (`pdf_report.py`), KV/in-memory session store (`session_store.py`), and REST endpoints (`main.py`).
- `data/synthetic/`: Synthetic, non-PII demo fixtures for FY 2024-25.
- `docs/`: Architecture, API, Design System, Tax Rules (`TAX_RULES.md`), Knowledge Base (`KNOWLEDGE_BASE.md`), NLP Evaluation (`NLP_EVALUATION.md`), and Test Matrix (`TEST_MATRIX.md`) documentation.
- `vercel.json` & `requirements.txt`: Single-project Vercel deployment configuration (static frontend + Python runtime for `/api/*` and `/health`).

## Development Rules

1. **Privacy & Security**: Never commit `.env` files, real PAN/TAN numbers, personal Form 16 PDFs, or local SQLite databases. All demo fixtures must remain synthetic and masked.
2. **Tax Engine Accuracy**: All tax calculations in `backend/app/tax_engine.py` must be deterministic, unit-tested in `backend/tests/test_tax_engine.py`, and include 4% Health & Education Cess and Section 87A rebate rules.
3. **Frontend Consistency**: Preserve the design tokens and typography defined in `docs/DESIGN_SYSTEM.md` (`#0D1C32` Deep Navy, `#0066FF` Electric Blue, Red Hat Text / Instrument Sans / Red Hat Mono).
4. **Testing Before Commit**:
   - Backend: `cd backend && pytest -v`
   - Frontend: `cd frontend && npm test && npm run build`
