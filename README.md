# TaxVoice AI

**Your taxes. Your voice. Your clarity.**

TaxVoice AI is a voice-first, AI-powered Indian Income Tax preparation prototype (FY 2024-25 / AY 2025-26 and FY 2025-26 / AY 2026-27) featuring a clean, minimal fintech interface, a deterministic Old vs. New Regime tax engine, Form 16 PDF extraction, and a conversational assistant.

---

### Hackathon Judges — Quick Start

```bash
git clone https://github.com/ASingha165/TaxVoice-AI.git
cd TaxVoice-AI
docker compose up --build
```

Open `http://localhost:3000`.

No `.env` file or API keys required.

> **Disclaimer & Scope**: TaxVoice AI is an educational prototype using synthetic demo data (`data/synthetic/`). It supports ordinary-rate salaried and interest income for **FY 2024-25** and **FY 2025-26**. It does **not** model capital gains, business/professional income (ITR-3/4), surcharge (>₹50L), or Tax Year 2026-27 computations. Browser `SpeechRecognition` requires a Chromium-based browser with microphone permission; **Wispr Flow** desktop dictation works directly via the standard text input box. Requires Docker & Docker Compose for containerized launch.

---

## Features

- **Voice-First Tax Assistant**: Browser `SpeechRecognition` + `SpeechSynthesis` where supported, with a standard text input fallback (compatible with Wispr Flow dictation), financial entity extraction, follow-up questions, and explicit user confirmation before saving.
- **Document Intelligence (Form 16 PDF)**: Multipart `.pdf` upload (max 5 MB) with PyMuPDF (`pymupdf`) text extraction, optional OCR fallback disclosure, temporary file cleanup, and a validation/correction UI.
- **Deterministic Tax Engine (FY 2024-25)**: Accurate slab-by-slab calculations for both New Regime (₹75,000 standard deduction, ₹7L 87A rebate) and Old Regime (₹50,000 standard deduction, HRA, Chapter VI-A caps, age-bracket exemptions, 4% Health & Education Cess).
- **8-Screen Fintech UI & PDF Export**: Landing Page, User Dashboard, Voice Assistant, Document Center, Financial Profile, Tax Analysis, Tax Report (with downloadable ReportLab PDF via `/api/v1/reports/pdf`), and Settings.
- **Synthetic Demo Data**: Pre-loaded non-PII fixtures (`data/synthetic/`) for instant local evaluation.
- **Docker Ready**: Multi-container setup with Nginx-served frontend and FastAPI backend.

---

## Project Structure

```text
TaxVoice-AI/
├── backend/                  # FastAPI application & Indian Income Tax engine
│   ├── app/                  # API routes, models, tax engine, voice processor
│   ├── tests/                # Pytest unit & API integration tests
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/                 # Web UI & static/proxy server
│   ├── public/               # 8 HTML pages + shared API client (js/api-client.js)
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── server.js
├── data/
│   └── synthetic/            # Non-PII synthetic demo JSON fixtures
├── docs/
│   ├── API.md                # REST API reference
│   ├── ARCHITECTURE.md       # System architecture & security model
│   └── DESIGN_SYSTEM.md      # Visual design tokens & typography
├── .env.example              # Placeholder environment variables
├── .gitignore
├── AGENTS.md                 # AI coding agent guidelines
├── docker-compose.yml        # Full-stack container orchestration
├── LICENSE                   # MIT License
└── README.md
```

---

## Setup & Installation

### Prerequisites
- **Python** 3.11+
- **Node.js** 20+
- **Docker & Docker Compose** (optional, for containerized deployment)

### 1. Clone & Configure Environment
```bash
git clone https://github.com/ASingha165/TaxVoice-AI.git
cd TaxVoice-AI
cp .env.example .env
```

### 2. Run Backend Locally
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
The API will be available at `http://localhost:8000` (Swagger UI at `http://localhost:8000/docs`).

### 3. Run Frontend Locally
In a separate terminal:
```bash
cd frontend
npm start
```
Open `http://localhost:3000` in your browser.

### 4. Deploy to Vercel (Single-Project Full Stack)
TaxVoice AI is configured for single-project deployment on **Vercel** (`vercel.json`, `api/index.py`, `requirements.txt`):
1. Import `https://github.com/ASingha165/TaxVoice-AI` in the Vercel Dashboard.
2. Keep Root Directory as `.` (Vercel reads `vercel.json` automatically: `frontend/public` for static UI and `api/index.py` for FastAPI).
3. *(Optional, recommended for durable multi-user sessions)* Add `KV_REST_API_URL` and `KV_REST_API_TOKEN` (from Vercel KV / Upstash Redis free tier) in Vercel Environment Variables.

### 5. Run with Docker Compose (Local)
```bash
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`

---

## Testing

### Backend Tests (Pytest)
```bash
cd backend
pytest -v
```

### Frontend Smoke Tests & Build Check
```bash
cd frontend
npm test
npm run build
```

---

## Documentation

- [System Architecture](docs/ARCHITECTURE.md)
- [REST API Reference](docs/API.md)
- [Tax Rules & Scope](docs/TAX_RULES.md)
- [Tax Knowledge Base](docs/KNOWLEDGE_BASE.md)
- [NLP Evaluation](docs/NLP_EVALUATION.md)
- [Test Matrix](docs/TEST_MATRIX.md)
- [Design System](docs/DESIGN_SYSTEM.md)
- [Agent Guidelines](AGENTS.md)

---

## License

This project is licensed under the [MIT License](LICENSE).
