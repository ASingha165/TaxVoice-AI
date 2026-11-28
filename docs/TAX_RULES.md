# Tax calculation scope and source register

Last reviewed: 2026-11-28

## Supported financial years

The deterministic estimate engine currently supports:

- FY 2024-25 / AY 2025-26
- FY 2025-26 / AY 2026-27

A financial-year and assessment-year mismatch is rejected. The engine must never silently apply a different year's slabs.

## New-regime slab tables

### FY 2024-25 (AY 2025-26)

| Taxable income band | Rate |
|---|---:|
| Up to ₹3,00,000 | Nil |
| ₹3,00,001–₹7,00,000 | 5% |
| ₹7,00,001–₹10,00,000 | 10% |
| ₹10,00,001–₹12,00,000 | 15% |
| ₹12,00,001–₹15,00,000 | 20% |
| Above ₹15,00,000 | 30% |

Section 87A rebate: resident individuals with total income up to ₹7,00,000, capped at ₹25,000, with marginal relief immediately above the threshold. New-regime standard deduction for eligible salary income: ₹75,000.

### FY 2025-26 (AY 2026-27)

| Taxable income band | Rate |
|---|---:|
| Up to ₹4,00,000 | Nil |
| ₹4,00,001–₹8,00,000 | 5% |
| ₹8,00,001–₹12,00,000 | 10% |
| ₹12,00,001–₹16,00,000 | 15% |
| ₹16,00,001–₹20,00,000 | 20% |
| ₹20,00,001–₹24,00,000 | 25% |
| Above ₹24,00,000 | 30% |

Section 87A rebate: resident individuals with total income up to ₹12,00,000, capped at ₹60,000, with marginal relief immediately above the threshold. New-regime standard deduction for eligible salary income: ₹75,000.

## Old-regime scope

The engine uses the ordinary individual slab bands with age-based basic exemption thresholds (₹2.5 lakh below 60, ₹3 lakh for age 60–79, ₹5 lakh for age 80+), ₹50,000 salary standard deduction, and the simplified deduction caps encoded in `tax_engine.py`. Section 87A rebate is limited to resident individuals with total income up to ₹5 lakh and capped at ₹12,500.

## Explicit limitations

This is an educational estimate, not an ITR preparation or filing system. It does not calculate special-rate income (including capital gains and lottery income), business/professional income, surcharge or surcharge marginal relief, or all exemptions, deductions, credits, and taxpayer-specific eligibility rules. The current Section 80D calculation is simplified and does not capture all insured-person/health-check-up conditions. Section 24(b) home-loan eligibility depends on property use and statutory conditions not captured by the profile. Residency must be confirmed for Section 87A. Do not use results as a final tax return or payment instruction.

## Official sources

- Income Tax Department, Salaried Individuals for AY 2026-27: https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1
- Income Tax Department, Salaried Individuals for AY 2025-26: https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-3
- Income Tax Department, FAQs on New vs Old Tax Regime: https://www.incometax.gov.in/iec/foportal/help/new-tax-vs-old-tax-regime-faqs
- Government of India, Finance Bill 2025: https://www.indiabudget.gov.in/budget2025-26/doc/Finance_Bill.pdf

The official AY 2026-27 portal and Finance Bill 2025 are the primary references for the FY 2025-26 slab and rebate changes. Recheck the law and official portal before adding any subsequent financial year.
