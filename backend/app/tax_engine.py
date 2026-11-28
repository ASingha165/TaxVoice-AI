"""Indian income-tax estimates for FY 2024-25 and FY 2025-26.

Scope is intentionally limited to ordinary-rate individual income. Special-rate
income, surcharge, marginal relief on surcharge, and several ITR schedules are
not modelled; see disclosures returned to callers.
"""

from app.models import FinancialProfileInput, RegimeBreakdown, RegimeComparisonResponse

CESS_RATE = 0.04
SUPPORTED_FY_MAP = {"2024-25": "2025-26", "2025-26": "2026-27"}
BASE_DISCLOSURES = [
    "Estimate covers salary and other income treated at ordinary slab rates; it is not an ITR filing or tax opinion.",
    "Capital gains, lottery/special-rate income, business or professional income, surcharge, surcharge marginal relief, and several exemptions/credits are not modelled.",
    "Section 87A rebates are modelled for resident individuals only. Confirm residential status and all eligibility conditions before relying on the estimate.",
    "Old-regime Section 80D limits depend on age and covered persons; this simplified model uses the taxpayer age bracket and may not capture every family/ preventive-check-up condition.",
]


def compute_slab_tax(taxable_income: float, slabs: list[tuple[float, float]]) -> float:
    """Compute progressive tax across ordered (upper_limit, rate) slabs."""
    if taxable_income <= 0:
        return 0.0
    tax = 0.0
    prev_limit = 0.0
    for upper_limit, rate in slabs:
        if taxable_income <= prev_limit:
            break
        tax += (min(taxable_income, upper_limit) - prev_limit) * rate
        prev_limit = upper_limit
    return round(tax, 2)


def _new_regime_rules(financial_year: str) -> tuple[list[tuple[float, float]], float, float]:
    """Return (slabs, rebate threshold, maximum 87A rebate) for the selected FY."""
    if financial_year == "2024-25":
        return [
            (300_000.0, 0.00), (700_000.0, 0.05), (1_000_000.0, 0.10),
            (1_200_000.0, 0.15), (1_500_000.0, 0.20), (float("inf"), 0.30),
        ], 700_000.0, 25_000.0
    if financial_year == "2025-26":
        return [
            (400_000.0, 0.00), (800_000.0, 0.05), (1_200_000.0, 0.10),
            (1_600_000.0, 0.15), (2_000_000.0, 0.20), (2_400_000.0, 0.25),
            (float("inf"), 0.30),
        ], 1_200_000.0, 60_000.0
    raise ValueError(f"Unsupported financial year: {financial_year}. Supported years: {', '.join(SUPPORTED_FY_MAP)}")


def _apply_87a_and_marginal_relief(
    slab_tax: float, taxable_income: float, threshold: float, max_rebate: float,
    is_resident: bool,
) -> float:
    """Return Section 87A rebate including the statutory marginal-relief cap."""
    if not is_resident or taxable_income <= 0:
        return 0.0
    if taxable_income <= threshold:
        return round(min(slab_tax, max_rebate), 2)
    excess_income = taxable_income - threshold
    marginal_relief = max(0.0, slab_tax - excess_income)
    return round(min(slab_tax, marginal_relief), 2)


def compute_hra_exemption(profile: FinancialProfileInput) -> float:
    """Compute the simplified Section 10(13A) least-of-three HRA exemption."""
    inc = profile.income
    if inc.hra_received <= 0 or inc.rent_paid <= 0 or inc.basic_salary <= 0:
        return 0.0
    metro_cap = (0.50 if inc.is_metro else 0.40) * inc.basic_salary
    rent_minus_10_pct = max(0.0, inc.rent_paid - 0.10 * inc.basic_salary)
    return round(min(inc.hra_received, metro_cap, rent_minus_10_pct), 2)


def compute_new_regime(profile: FinancialProfileInput) -> RegimeBreakdown:
    """Compute new-regime tax using the selected financial year's slab rules."""
    inc = profile.income
    gross_total = inc.gross_salary + inc.other_income
    std_deduction = min(75_000.0, inc.gross_salary)
    taxable_income = max(0.0, gross_total - std_deduction)
    slabs, rebate_threshold, max_rebate = _new_regime_rules(profile.financial_year)
    slab_tax = compute_slab_tax(taxable_income, slabs)
    rebate_87a = _apply_87a_and_marginal_relief(
        slab_tax, taxable_income, rebate_threshold, max_rebate,
        profile.is_resident_individual,
    )
    tax_after_rebate = max(0.0, slab_tax - rebate_87a)
    cess = round(tax_after_rebate * CESS_RATE, 2)
    total_tax = round(tax_after_rebate + cess, 2)
    net_payable = round(max(0.0, total_tax - profile.tds_paid), 2)
    refund_due = round(max(0.0, profile.tds_paid - total_tax), 2)
    return RegimeBreakdown(
        regime="new", gross_total_income=round(gross_total, 2),
        standard_deduction=round(std_deduction, 2), hra_exemption=0.0,
        chapter_vi_a_deductions=0.0, taxable_income=round(taxable_income, 2),
        slab_tax=slab_tax, rebate_87a=rebate_87a, health_education_cess=cess,
        total_tax_liability=total_tax, net_tax_payable=net_payable, refund_due=refund_due,
    )


def compute_old_regime(profile: FinancialProfileInput) -> RegimeBreakdown:
    """Compute old-regime tax using the applicable age-based basic exemption."""
    inc = profile.income
    ded = profile.deductions
    gross_total = inc.gross_salary + inc.other_income
    std_deduction = min(50_000.0, inc.gross_salary)
    hra_exemption = compute_hra_exemption(profile)
    capped_80c = min(ded.section_80c, 150_000.0)
    max_80d = 50_000.0 if profile.age_bracket != "below_60" else 25_000.0
    capped_80d = min(ded.section_80d, max_80d)
    capped_80ccd_1b = min(ded.section_80ccd_1b, 50_000.0)
    capped_home_loan = min(ded.home_loan_interest, 200_000.0)
    total_deductions = capped_80c + capped_80d + capped_80ccd_1b + capped_home_loan
    taxable_income = max(0.0, gross_total - std_deduction - hra_exemption - total_deductions)

    basic_exempt = ({"below_60": 250_000.0, "60_to_80": 300_000.0, "above_80": 500_000.0}[profile.age_bracket] if profile.is_resident_individual else 250_000.0)
    old_slabs = [
        (basic_exempt, 0.00), (500_000.0, 0.05),
        (1_000_000.0, 0.20), (float("inf"), 0.30),
    ]
    slab_tax = compute_slab_tax(taxable_income, old_slabs)
    rebate_87a = min(slab_tax, 12_500.0) if profile.is_resident_individual and taxable_income <= 500_000.0 else 0.0
    tax_after_rebate = max(0.0, slab_tax - rebate_87a)
    cess = round(tax_after_rebate * CESS_RATE, 2)
    total_tax = round(tax_after_rebate + cess, 2)
    net_payable = round(max(0.0, total_tax - profile.tds_paid), 2)
    refund_due = round(max(0.0, profile.tds_paid - total_tax), 2)
    return RegimeBreakdown(
        regime="old", gross_total_income=round(gross_total, 2),
        standard_deduction=round(std_deduction, 2), hra_exemption=hra_exemption,
        chapter_vi_a_deductions=round(total_deductions, 2),
        taxable_income=round(taxable_income, 2), slab_tax=slab_tax,
        rebate_87a=round(rebate_87a, 2), health_education_cess=cess,
        total_tax_liability=total_tax, net_tax_payable=net_payable, refund_due=refund_due,
    )


def compare_regimes(profile: FinancialProfileInput) -> RegimeComparisonResponse:
    """Compare New vs Old regime for a supported FY and recommend lower tax."""
    if profile.financial_year not in SUPPORTED_FY_MAP:
        raise ValueError(
            f"Unsupported financial year: {profile.financial_year}. "
            f"Supported years: {', '.join(SUPPORTED_FY_MAP)}."
        )
    expected_ay = SUPPORTED_FY_MAP[profile.financial_year]
    if profile.assessment_year != expected_ay:
        raise ValueError(f"FY {profile.financial_year} must map to AY {expected_ay}.")
    new_res = compute_new_regime(profile)
    old_res = compute_old_regime(profile)
    if new_res.total_tax_liability <= old_res.total_tax_liability:
        recommended = "new"
        savings = round(old_res.total_tax_liability - new_res.total_tax_liability, 2)
    else:
        recommended = "old"
        savings = round(new_res.total_tax_liability - old_res.total_tax_liability, 2)
    disclosures = list(BASE_DISCLOSURES)
    if not profile.is_resident_individual:
        disclosures.append("Non-residents use the ₹2,50,000 old-regime basic exemption regardless of age in this simplified model.")
    if max(new_res.gross_total_income, old_res.gross_total_income) > 5_000_000:
        disclosures.append("Income exceeds ₹50,00,000; surcharge is not included and actual liability may be higher.")
    return RegimeComparisonResponse(
        financial_year=profile.financial_year,
        assessment_year=SUPPORTED_FY_MAP[profile.financial_year],
        recommended_regime=recommended, estimated_savings=savings,
        new_regime=new_res, old_regime=old_res, disclosures=disclosures,
    )
