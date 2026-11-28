# TaxVoice AI — Stabilization test matrix

Last updated: 2026-11-28 (UTC)

This log distinguishes source changes from executed verification. A GitHub contents-API write is not a test run and does not prove Vercel deployed the commit.

## Current regression coverage

| Area | Scenarios | Test location / command | Status |
|---|---|---|---|
| Tax slabs | FY 2024-25 and FY 2025-26 slab and rebate examples | `backend/tests/test_tax_engine.py`; `cd backend && pytest -q` | Existing tests present; execution not available in this connector session |
| FY/AY mapping | Reject mismatched AY | `test_fy_assessment_year_mismatch_is_rejected` | Existing test present; not executed |
| Residency | Non-resident must not receive Section 87A rebate; age-based old-regime exemption not applied | `test_nonresident_senior_uses_basic_250k_old_regime_exemption` | Added 2026-11-28; not executed |
| Voice data integrity | Do not infer basic salary as 50% of gross salary | `test_voice_does_not_infer_basic_salary_from_gross_salary` | Added 2026-11-28; not executed |
| Voice without profile | No demo profile or fabricated calculation | `test_voice_without_profile_does_not_use_demo_taxpayer_data` | Added 2026-11-28; not executed |
| Voice extraction without profile | Return extracted preview and require profile before tax calculation | `test_voice_extraction_without_profile_returns_preview_not_calculation` | Added 2026-11-28; not executed |
| API/session | Session isolation, route registration, profile update | `backend/tests/test_tax_engine.py` | Existing coverage present; not executed |
| Documents | Synthetic Form 16 extraction, invalid file and size limit | `backend/tests/test_tax_engine.py` | Existing coverage present; not executed |
| PDF report | End-to-end PDF generation | `test_end_to_end_workflow_and_pdf_generation` | Existing coverage present; not executed |
| Frontend | SpeechRecognition lifecycle, Wispr Flow dictation, keyboard send, duplicate submissions | Browser automation/manual microphone checks required | Not run |
| Deployment | Vercel health, deployed SHA, API smoke tests | `https://tax-voice-ai.vercel.app/health` and API routes | Not run in this cycle |

## Execution record

### 2026-11-28 — source-only repair cycle

- Repository source was retrieved through the connected GitHub integration.
- Corrected old-regime basic exemption logic so non-residents do not receive resident-only age-based ₹3 lakh / ₹5 lakh thresholds.
- Removed voice assistant's fallback to a synthetic demo profile when called without a session profile.
- Removed automatic inference of basic salary as 50% of gross salary.
- Added four regression tests for these behaviors.
- Test execution: **NOT RUN**. The available GitHub file connector can read and write source files but does not provide a local Python runtime, pytest execution, or browser microphone.
- Deployment verification: **NOT RUN**. A repository commit is not evidence of a successful Vercel deployment.
- Browser/microphone verification: **NOT RUN**.

## Required commands in a checkout

```bash
cd backend
python -m pytest -v
python -m pytest -v
```

Run frontend checks from `frontend/` using the scripts declared in `package.json`. Run browser automation only with an available browser; a physical microphone test must be reported separately.

## Known unverified limitations

- The simplified tax engine still excludes surcharge and surcharge marginal relief, special-rate income, complex residency/source rules, and several eligibility conditions. Do not use it to file a return or make a tax payment.
- Voice extraction currently supports only a subset of financial fields and number-expression variants; it needs broader parser coverage and ambiguity handling.
- The browser's SpeechRecognition and Wispr Flow integration still require real browser testing. The website cannot activate a separate Wispr Flow desktop application through ordinary web APIs.
- A successful GitHub update does not verify build, serverless bundle size, Vercel deployment, or production runtime behavior.
