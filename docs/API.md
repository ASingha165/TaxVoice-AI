# TaxVoice AI — REST API Documentation

Base URL (local): `http://localhost:8000`  
API Prefix: `/api/v1`

Interactive OpenAPI/Swagger docs are automatically available at `http://localhost:8000/docs` when the backend is running.

---

## Endpoints

### 1. Health Check
- **GET** `/health`
- **Response (`200 OK`)**:
```json
{
  "status": "ok",
  "service": "TaxVoice AI API",
  "environment": "development"
}
```

### 2. Get or Update Active Financial Profile
- **GET** `/api/v1/profile` — Returns the active session taxpayer profile (initialized from `data/synthetic/demo_profile_fy2024_25.json`).
- **PUT** `/api/v1/profile` — Saves validated profile updates after user confirmation.
- **POST** `/api/v1/profile/reset` — Resets the session profile and documents to synthetic demo fixtures.

### 3. Compare Tax Regimes
- **POST** `/api/v1/tax/compare`
- **Request Body**:
```json
{
  "financial_year": "2024-25",
  "assessment_year": "2025-26",
  "age_bracket": "below_60",
  "income": {
    "gross_salary": 1800000,
    "basic_salary": 900000,
    "hra_received": 300000,
    "rent_paid": 360000,
    "is_metro": true,
    "other_income": 45000
  },
  "deductions": {
    "section_80c": 150000,
    "section_80d": 25000,
    "section_80ccd_1b": 50000,
    "home_loan_interest": 0
  },
  "tds_paid": 192000
}
```
- **Response (`200 OK`)**: Returns `recommended_regime` (`"new"` or `"old"`), `estimated_savings`, and full `new_regime` and `old_regime` breakdowns (`taxable_income`, `slab_tax`, `rebate_87a`, `health_education_cess`, `total_tax_liability`, `net_tax_payable`, `refund_due`).

### 4. Voice Assistant Query
- **POST** `/api/v1/voice/query`
- **Request Body**:
```json
{
  "transcript": "Which tax regime saves me more money?"
}
```
- **Response (`200 OK`)**:
```json
{
  "intent": "regime_comparison",
  "reply": "For FY 2024-25, the Old Regime is recommended for your profile...",
  "mode": "deterministic",
  "comparison": { "...": "..." }
}
```

### 5. List Synthetic Documents
- **GET** `/api/v1/documents`
- **Description**: Returns synthetic Form 16, AIS, 80C, and 80D extracted document metadata.

### 6. List Sample Voice Transcripts
- **GET** `/api/v1/voice/transcripts`
- **Description**: Returns synthetic sample conversation turns.

### 7. Get Tax Report Summary
- **GET** `/api/v1/reports/summary`
- **Description**: Returns a complete structured tax summary combining the synthetic taxpayer profile and regime comparison.
