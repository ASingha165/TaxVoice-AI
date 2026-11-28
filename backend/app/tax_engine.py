"""Indian Income Tax calculation engine for FY 2024-25 (AY 2025-26)."""

from app.models import (
    FinancialProfileInput,
    RegimeBreakdown,
    RegimeComparisonResponse,
)

NEW_REGIME_STD_DEDUCTION = 75_000.0
OLD_REGIME_STD_DEDUCTION = 50_000.0
CESS_RATE = 0.04

SUPPORTED_FY_MAP = {
    "2024-25": "2025-26",
    "2025-26": "2026-27",
}

BASE_DISCLOSURES = [
    "Supports salaried and interest income (ITR-1 scope) under FY 2024-25 slab rules.",
    "Capital gains, business/freelance income (ITR-3/4), and surcharge above ₹50,00,000 are not modeled.",
]


def compute_slab_tax(taxable_income: float, slabs: list[tuple[float, float]]) -> float:
    """Compute progressive income tax across ordered (upper_limit, rate) slabs."""
    if taxable_income <= 0:
        return 0.0

    tax = 0.0
    prev_limit = 0.0
    for upper_limit, rate in slabs:
        if taxable_income <= prev_limit:
            break
        taxable_in_slab = min(taxable_income, upper_limit) - prev_limit
        tax += taxable_in_slab * rate
        prev_limit = upper_limit
    return round(tax, 2)


def compute_hra_exemption(profile: FinancialProfileInput) -> float:
    """Compute Section 10(13A) HRA exemption for the Old Regime."""
    inc = profile.income
    if inc.hra_received <= 0 or inc.rent_paid <= 0 or inc.basic_salary <= 0:
        return 0.0

    metro_cap = (0.50 if inc.is_metro else 0.40) * inc.basic_salary
    rent_minus_10_pct = max(0.0, inc.rent_paid - 0.10 * inc.basic_salary)
    return round(min(inc.hra_received, metro_cap, rent_minus_10_pct), 2)


def compute_new_regime(profile: FinancialProfileInput) -> RegimeBreakdown:
    """Compute tax liability under the New Tax Regime (FY 2024-25)."""
    inc = profile.income
    gross_total = inc.gross_salary + inc.other_income
    std_deduction = min(NEW_REGIME_STD_DEDUCTION, inc.gross_salary)
    taxable_income = max(0.0, gross_total - std_deduction)

    new_slabs = [
        (300_000.0, 0.00),
        (700_000.0, 0.05),
        (1_000_000.0, 0.10),
        (1_200_000.0, 0.15),
        (1_500_000.0, 0.20),
        (float("inf"), 0.30),
    ]
    slab_tax = compute_slab_tax(taxable_income, new_slabs)
    rebate_87a = min(slab_tax, 25_000.0) if taxable_income <= 700_000.0 else 0.0
    tax_after_rebate = max(0.0, slab_tax - rebate_87a)
    cess = round(tax_after_rebate * CESS_RATE, 2)
    total_tax = round(tax_after_rebate + cess, 2)

    net_payable = round(max(0.0, total_tax - profile.tds_paid), 2)
    refund_due = round(max(0.0, profile.tds_paid - total_tax), 2)

    return RegimeBreakdown(
        regime="new",
        gross_total_income=round(gross_total, 2),
        standard_deduction=round(std_deduction, 2),
        hra_exemption=0.0,
        chapter_vi_a_deductions=0.0,
        taxable_income=round(taxable_income, 2),
        slab_tax=slab_tax,
        rebate_87a=round(rebate_87a, 2),
        health_education_cess=cess,
        total_tax_liability=total_tax,
        net_tax_payable=net_payable,
        refund_due=refund_due,
    )


def compute_old_regime(profile: FinancialProfileInput) -> RegimeBreakdown:
    """Compute tax liability under the Old Tax Regime (FY 2024-25)."""
    inc = profile.income
    ded = profile.deductions
    gross_total = inc.gross_salary + inc.other_income
    std_deduction = min(OLD_REGIME_STD_DEDUCTION, inc.gross_salary)
    hra_exemption = compute_hra_exemption(profile)

    capped_80c = min(ded.section_80c, 150_000.0)
    max_80d = 50_000.0 if profile.age_bracket != "below_60" else 25_000.0
    capped_80d = min(ded.section_80d, max_80d)
    capped_80ccd_1b = min(ded.section_80ccd_1b, 50_000.0)
    capped_home_loan = min(ded.home_loan_interest, 200_000.0)
    total_deductions = capped_80c + capped_80d + capped_80ccd_1b + capped_home_loan

    taxable_income = max(
        0.0, gross_total - std_deduction - hra_exemption - total_deductions
    )

    basic_exempt = 250_000.0
    if profile.age_bracket == "60_to_80":
        basic_exempt = 300_000.0
    elif profile.age_bracket == "above_80":
        basic_exempt = 500_000.0

    old_slabs = [
        (basic_exempt, 0.00),
        (500_000.0, 0.05),
        (1_000_000.0, 0.20),
        (float("inf"), 0.30),
    ]
    slab_tax = compute_slab_tax(taxable_income, old_slabs)
    rebate_87a = min(slab_tax, 12_500.0) if taxable_income <= 500_000.0 else 0.0
    tax_after_rebate = max(0.0, slab_tax - rebate_87a)
    cess = round(tax_after_rebate * CESS_RATE, 2)
    total_tax = round(tax_after_rebate + cess, 2)

    net_payable = round(max(0.0, total_tax - profile.tds_paid), 2)
    refund_due = round(max(0.0, profile.tds_paid - total_tax), 2)

    return RegimeBreakdown(
        regime="old",
        gross_total_income=round(gross_total, 2),
        standard_deduction=round(std_deduction, 2),
        hra_exemption=hra_exemption,
        chapter_vi_a_deductions=round(total_deductions, 2),
        taxable_income=round(taxable_income, 2),
        slab_tax=slab_tax,
        rebate_87a=round(rebate_87a, 2),
        health_education_cess=cess,
        total_tax_liability=total_tax,
        net_tax_payable=net_payable,
        refund_due=refund_due,
    )


def compare_regimes(profile: FinancialProfileInput) -> RegimeComparisonResponse:
    """Compare New vs Old regime and recommend the lower-tax option."""
    new_res = compute_new_regime(profile)
    old_res = compute_old_regime(profile)

    if new_res.total_tax_liability <= old_res.total_tax_liability:
        recommended = "new"
        savings = round(old_res.total_tax_liability - new_res.total_tax_liability, 2)
    else:
        recommended = "old"
        savings = round(new_res.total_tax_liability - old_res.total_tax_liability, 2)

    disclosures = list(BASE_DISCLOSURES)
    if new_res.gross_total_income > 5_000_000 or old_res.gross_total_income > 5_000_000:
        disclosures.append("Income exceeds ₹50,00,000; surcharge is not included in this estimate.")
    if profile.financial_year not in SUPPORTED_FY_MAP:
        disclosures.append(
            f"FY {profile.financial_year} is outside primary FY 2024-25 rules; using FY 2024-25 baseline slabs."
        )

    return RegimeComparisonResponse(
        financial_year=profile.financial_year,
        assessment_year=SUPPORTED_FY_MAP.get(profile.financial_year, profile.assessment_year),
        recommended_regime=recommended,
        estimated_savings=savings,
        new_regime=new_res,
        old_regime=old_res,
        disclosures=disclosures,
    )
