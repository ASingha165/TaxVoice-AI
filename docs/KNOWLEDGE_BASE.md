# TaxVoice AI — Grounded Tax Knowledge Base

Last reviewed: 2026-11-28

Numerical tax computations are executed exclusively by the deterministic engine in `backend/app/tax_engine.py`. Conversational explanations and statutory summaries are served from `backend/app/tax_knowledge.py`.

## Covered Topics & Applicable Financial Years

| Key | Topic | Applicable FYs |
|---|---|---|
| `tax_year_changes` | Recent Indian Income Tax changes (FY 2024-25, FY 2025-26, Income-tax Act, 2025 transition) | 2024-25, 2025-26 |
| `year_explanation` | Financial Year (FY), Assessment Year (AY), and Tax Year terminology | 2024-25, 2025-26 |
| `tax_slabs` | New Regime & Old Regime slab rates | 2024-25, 2025-26 |
| `standard_deduction` | Salaried standard deduction (₹75,000 New / ₹50,000 Old) | 2024-25, 2025-26 |
| `section_87a` | Section 87A rebate thresholds (₹7L / ₹12L New, ₹5L Old) & marginal relief | 2024-25, 2025-26 |
| `hra` | Section 10(13A) House Rent Allowance exemption | 2024-25, 2025-26 |
| `section_80c` | Section 80C investment cap (₹1,50,000) | 2024-25, 2025-26 |
| `section_80d` | Section 80D health insurance deduction | 2024-25, 2025-26 |
| `section_80ccd_1b` | Section 80CCD(1B) NPS deduction (₹50,000) | 2024-25, 2025-26 |
| `home_loan_and_hra` | Section 24(b) home loan interest & combined HRA eligibility | 2024-25, 2025-26 |
| `tds_and_form16` | Form 16 Part A/B, TDS credit, AIS & Form 26AS reconciliation | 2024-25, 2025-26 |

## Authoritative Sources

- Income Tax Department — Salaried Individuals for AY 2026-27: https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1
- Income Tax Department — Salaried Individuals for AY 2025-26: https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-3
- Income Tax Department — New vs Old Tax Regime FAQs: https://www.incometax.gov.in/iec/foportal/help/new-tax-vs-old-tax-regime-faqs
- Income Tax Department — Objective and Scope of the Income-tax Act, 2025: https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/objective-and-scope-new-act
- Government of India — Finance Bill 2025: https://www.indiabudget.gov.in/budget2025-26/doc/Finance_Bill.pdf

## Unsupported Scope

- Tax Year 2026-27 (effective 1 April 2026) computations are not yet implemented.
- Capital gains, lottery/special-rate income, business/professional income (ITR-3/4), and surcharge above ₹50,00,000 are excluded and disclosed in API responses.
