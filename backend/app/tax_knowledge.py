"""Maintainable, grounded Indian Income Tax knowledge base.

Sources reviewed: 2026-11-28. Numerical computations remain strictly in
backend/app/tax_engine.py; this module provides authoritative explanations,
scope disclosures, and official source citations.
"""

from typing import TypedDict


class KnowledgeEntry(TypedDict):
    topic: str
    applicable_fys: list[str]
    summary: str
    sources: list[str]
    reviewed_on: str


TAX_KNOWLEDGE_BASE: dict[str, KnowledgeEntry] = {
    "tax_year_changes": {
        "topic": "Recent Indian Income Tax Changes (FY 2024-25, FY 2025-26 & Income-tax Act, 2025)",
        "applicable_fys": ["2024-25", "2025-26"],
        "summary": (
            "For FY 2025-26 (AY 2026-27), the new-regime nil-tax slab rose to ₹4,00,000 and the "
            "resident-individual Section 87A rebate rose to ₹60,000 on eligible taxable income up to "
            "₹12,00,000 (with marginal relief above ₹12,00,000). Standard deduction for eligible "
            "salaried taxpayers under the new regime is ₹75,000. From 1 April 2026, the Income-tax "
            "Act, 2025 introduces 'Tax Year' terminology; FY 2025-26 returns remain governed by the "
            "1961 Act. Tax Year 2026-27 computations are not yet supported by this calculator."
        ),
        "sources": [
            "https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1",
            "https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/objective-and-scope-new-act",
            "https://www.indiabudget.gov.in/budget2025-26/doc/Finance_Bill.pdf",
        ],
        "reviewed_on": "2026-11-28",
    },
    "year_explanation": {
        "topic": "Financial Year (FY), Assessment Year (AY), and Tax Year Terminology",
        "applicable_fys": ["2024-25", "2025-26"],
        "summary": (
            "Under the Income-tax Act, 1961, Financial Year (FY) is the April–March period in which "
            "income is earned, and Assessment Year (AY) is the immediately following April–March year "
            "in which that income is assessed and filed (for example, FY 2024-25 maps to AY 2025-26, "
            "and FY 2025-26 maps to AY 2026-27). From 1 April 2026, the Income-tax Act, 2025 "
            "replaces FY/AY with a unified 'Tax Year'."
        ),
        "sources": [
            "https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/objective-and-scope-new-act",
        ],
        "reviewed_on": "2026-11-28",
    },
    "tax_slabs": {
        "topic": "Income Tax Slab Rates (FY 2024-25 & FY 2025-26)",
        "applicable_fys": ["2024-25", "2025-26"],
        "summary": (
            "FY 2025-26 (AY 2026-27) New Regime: 0–₹4L Nil, ₹4–8L 5%, ₹8–12L 10%, ₹12–16L 15%, "
            "₹16–20L 20%, ₹20–24L 25%, above ₹24L 30%. "
            "FY 2024-25 (AY 2025-26) New Regime: 0–₹3L Nil, ₹3–7L 5%, ₹7–10L 10%, ₹10–12L 15%, "
            "₹12–15L 20%, above ₹15L 30%. "
            "Old Regime: 0–₹2.5L Nil (₹3L for resident seniors 60–79; ₹5L for resident super-seniors 80+), "
            "₹2.5–5L 5%, ₹5–10L 20%, above ₹10L 30%. 4% Health & Education Cess applies on tax after rebate."
        ),
        "sources": [
            "https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1",
            "https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-3",
            "https://www.incometax.gov.in/iec/foportal/help/new-tax-vs-old-tax-regime-faqs",
        ],
        "reviewed_on": "2026-11-28",
    },
    "standard_deduction": {
        "topic": "Standard Deduction for Salaried Individuals",
        "applicable_fys": ["2024-25", "2025-26"],
        "summary": (
            "Eligible salaried individuals receive a ₹75,000 standard deduction under the New Regime "
            "and ₹50,000 under the Old Regime (capped at gross salary)."
        ),
        "sources": [
            "https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1",
            "https://www.incometax.gov.in/iec/foportal/help/new-tax-vs-old-tax-regime-faqs",
        ],
        "reviewed_on": "2026-11-28",
    },
    "section_87a": {
        "topic": "Section 87A Tax Rebate & Marginal Relief",
        "applicable_fys": ["2024-25", "2025-26"],
        "summary": (
            "Section 87A reduces tax to nil for eligible resident individuals with ordinary-rate "
            "taxable income up to ₹7,00,000 (max ₹25,000) in FY 2024-25 New Regime, ₹12,00,000 "
            "(max ₹60,000) in FY 2025-26 New Regime, and ₹5,00,000 (max ₹12,500) in Old Regime. "
            "Marginal relief limits tax just above the New Regime threshold to the excess income. "
            "Non-residents and special-rate incomes (such as capital gains) are not eligible."
        ),
        "sources": [
            "https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1",
            "https://www.indiabudget.gov.in/budget2025-26/doc/Finance_Bill.pdf",
        ],
        "reviewed_on": "2026-11-28",
    },
    "hra": {
        "topic": "House Rent Allowance (HRA) Exemption u/s 10(13A)",
        "applicable_fys": ["2024-25", "2025-26"],
        "summary": (
            "Available only under the Old Regime. Exempt HRA is the least of: (1) actual HRA "
            "received, (2) 50% of basic salary in metro cities (40% in non-metro), or (3) actual "
            "rent paid minus 10% of basic salary."
        ),
        "sources": [
            "https://www.incometax.gov.in/iec/foportal/help/new-tax-vs-old-tax-regime-faqs",
        ],
        "reviewed_on": "2026-11-28",
    },
    "section_80c": {
        "topic": "Section 80C Deductions",
        "applicable_fys": ["2024-25", "2025-26"],
        "summary": (
            "Available only under the Old Regime. Covers EPF, PPF, ELSS, life insurance, and "
            "principal repayment on home loans up to a combined cap of ₹1,50,000 per financial year."
        ),
        "sources": [
            "https://www.incometax.gov.in/iec/foportal/help/new-tax-vs-old-tax-regime-faqs",
        ],
        "reviewed_on": "2026-11-28",
    },
    "section_80d": {
        "topic": "Section 80D Health Insurance Deduction",
        "applicable_fys": ["2024-25", "2025-26"],
        "summary": (
            "Available only under the Old Regime. Allows deduction for medical insurance premiums "
            "(simplified model cap: ₹25,000 below age 60, ₹50,000 for resident senior citizens)."
        ),
        "sources": [
            "https://www.incometax.gov.in/iec/foportal/help/new-tax-vs-old-tax-regime-faqs",
        ],
        "reviewed_on": "2026-11-28",
    },
    "section_80ccd_1b": {
        "topic": "NPS Additional Deduction u/s 80CCD(1B)",
        "applicable_fys": ["2024-25", "2025-26"],
        "summary": (
            "Available only under the Old Regime. Provides an additional deduction of up to ₹50,000 "
            "for National Pension System (NPS) Tier-I contributions over and above the ₹1,50,000 "
            "Section 80C limit."
        ),
        "sources": [
            "https://www.incometax.gov.in/iec/foportal/help/new-tax-vs-old-tax-regime-faqs",
        ],
        "reviewed_on": "2026-11-28",
    },
    "home_loan_and_hra": {
        "topic": "Section 24(b) Home Loan Interest & Combined HRA Eligibility",
        "applicable_fys": ["2024-25", "2025-26"],
        "summary": (
            "Under the Old Regime, Section 24(b) allows up to ₹2,00,000 deduction on home loan "
            "interest for a self-occupied property. You can claim both HRA (u/s 10(13A)) and "
            "Section 24(b) home loan interest together if you genuinely pay rent for a residence "
            "where you work while owning another house (for example in another city or under "
            "bona fide separate living arrangements), subject to statutory verification."
        ),
        "sources": [
            "https://www.incometax.gov.in/iec/foportal/help/new-tax-vs-old-tax-regime-faqs",
        ],
        "reviewed_on": "2026-11-28",
    },
    "tds_and_form16": {
        "topic": "TDS Credit & Form 16 Verification",
        "applicable_fys": ["2024-25", "2025-26"],
        "summary": (
            "Form 16 (Part A & Part B) is issued by your employer summarizing salary paid, "
            "deductions reported, and Tax Deducted at Source (TDS). Always reconcile Form 16 TDS "
            "with AIS and Form 26AS on the Income Tax Portal before filing."
        ),
        "sources": [
            "https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1",
        ],
        "reviewed_on": "2026-11-28",
    },
}


def get_knowledge_entry(key: str) -> KnowledgeEntry:
    """Return a grounded knowledge entry by key."""
    return TAX_KNOWLEDGE_BASE[key]
