# TaxVoice AI — System Architecture

## 1. Overview

TaxVoice AI is a voice-first Indian Income Tax preparation platform designed for salaried and individual taxpayers (ITR-1 / ITR-2, FY 2024-25 / AY 2025-26). It separates the presentation layer (`frontend/`) from the deterministic tax calculation and conversational API (`backend/`).

```mermaid
flowchart LR
    User["Taxpayer Browser"] --> Frontend["Frontend (Nginx / Node.js :3000)"]
    Frontend -->|"/api/v1/*"| Backend["FastAPI Backend (:8000)"]
    Backend --> Voice["Voice Query Processor"]
    Backend --> Engine["Deterministic Tax Engine"]
    Voice --> Engine
    Backend --> Data["Synthetic Demo Data (data/synthetic/)"]
```

## 2. Component Breakdown

### Frontend (`frontend/`)
- **Multi-page Web UI (`frontend/public/`)**: Eight interconnected views built on Tailwind CSS and the TaxVoice AI Design System (`docs/DESIGN_SYSTEM.md`):
  - `index.html` — Product landing page & interactive voice prompt preview
  - `dashboard.html` — Taxpayer overview, filing progress, and quick actions
  - `voice.html` — Voice-first assistant interface with state indicators
  - `documents.html` — Document Center for Form 16, AIS, 80C, and 80D records
  - `profile.html` — Financial Profile editor across financial years
  - `analysis.html` — Old vs. New Regime side-by-side comparison
  - `report.html` — Exportable tax summary report
  - `settings.html` — Privacy, session, and preference controls
- **API Client (`frontend/public/js/api-client.js`)**: Lightweight fetch wrapper targeting `/api/v1`.
- **Reverse Proxy (`frontend/nginx.conf`)**: Serves static assets and proxies `/api/` and `/health` to the backend container.

### Backend (`backend/`)
- **FastAPI Application (`backend/app/main.py`)**: Exposes REST endpoints with CORS and Pydantic v2 validation.
- **Tax Engine (`backend/app/tax_engine.py`)**:
  - **New Regime (FY 2024-25)**: ₹75,000 standard deduction, updated progressive slabs (0%, 5%, 10%, 15%, 20%, 30%), Section 87A rebate up to ₹25,000 for taxable income ≤ ₹7,00,000, and 4% Health & Education Cess.
  - **Old Regime (FY 2024-25)**: ₹50,000 standard deduction, Section 10(13A) HRA exemption, Chapter VI-A caps (80C ₹1.5L, 80D ₹25k/₹50k, 80CCD(1B) ₹50k, 24(b) ₹2L), age-bracket basic exemption, Section 87A rebate up to ₹12,500 for taxable income ≤ ₹5,00,000, and 4% Cess.
- **Voice Assistant (`backend/app/voice_assistant.py`)**: Classifies conversational tax intents (`regime_comparison`, `hra_calculation`, `deductions_summary`, `tds_and_refund`) and grounds every response in the deterministic tax engine.

## 3. Security & Privacy Model

- **No Real PII in Source Control**: All demo fixtures in `data/synthetic/` use masked identifiers (`ABCDE****F`, `BLRD****1A`) and synthetic figures.
- **Environment-Driven Configuration**: Secrets and API keys are injected via `.env` (excluded from Git via `.gitignore`) and documented with placeholders in `.env.example`.
- **Upload & Database Exclusion**: `.gitignore` blocks local `.db`/`.sqlite` files and `.pdf` uploads from accidental commits.
