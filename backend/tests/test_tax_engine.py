"""Unit and API handler tests for TaxVoice AI."""

from app.main import (
    app,
    compare_tax_regimes,
    get_demo_profile,
    get_report_summary,
    health_check,
    list_demo_documents,
    list_demo_transcripts,
    query_voice_assistant,
)
from app.models import (
    DeductionDetails,
    FinancialProfileInput,
    IncomeDetails,
    VoiceQueryRequest,
)
from app.tax_engine import compare_regimes, compute_hra_exemption


def test_health_endpoint():
    body = health_check()
    assert body.status == "ok"
    assert body.service == "TaxVoice AI API"


def test_openapi_routes_registered():
    schema = app.openapi()
    paths = set(schema["paths"].keys())
    expected = {
        "/health",
        "/api/v1/profile",
        "/api/v1/tax/compare",
        "/api/v1/voice/query",
        "/api/v1/documents",
        "/api/v1/voice/transcripts",
        "/api/v1/reports/summary",
    }
    assert expected.issubset(paths)


def test_demo_profile_is_synthetic():
    body = get_demo_profile()
    assert body["is_synthetic"] is True
    assert body["pan_masked"] == "ABCDE****F"


def test_new_regime_rebate_87a_up_to_7l_taxable():
    profile = FinancialProfileInput(
        income=IncomeDetails(gross_salary=775_000),
        deductions=DeductionDetails(),
    )
    res = compare_regimes(profile)
    # 7,75,000 - 75,000 std deduction = 7,00,000 taxable -> 87A rebate makes tax 0
    assert res.new_regime.taxable_income == 700_000.0
    assert res.new_regime.total_tax_liability == 0.0


def test_old_regime_rebate_87a_and_senior_citizen_slabs():
    profile = FinancialProfileInput(
        age_bracket="60_to_80",
        income=IncomeDetails(gross_salary=550_000),
        deductions=DeductionDetails(),
    )
    res = compare_regimes(profile)
    # 5,50,000 - 50,000 std deduction = 5,00,000 taxable -> 87A rebate makes tax 0
    assert res.old_regime.taxable_income == 500_000.0
    assert res.old_regime.total_tax_liability == 0.0


def test_hra_exemption_metro():
    profile = FinancialProfileInput(
        income=IncomeDetails(
            gross_salary=1_800_000,
            basic_salary=900_000,
            hra_received=300_000,
            rent_paid=360_000,
            is_metro=True,
        )
    )
    # min(300000, 450000, 360000 - 90000=270000) = 270000
    assert compute_hra_exemption(profile) == 270_000.0


def test_cess_4_percent_applied():
    profile = FinancialProfileInput(
        income=IncomeDetails(gross_salary=1_075_000),
        deductions=DeductionDetails(),
    )
    res = compare_regimes(profile)
    # New regime taxable = 10,00,000 -> slab=50,000; cess=2,000; total=52,000
    assert res.new_regime.slab_tax == 50_000.0
    assert res.new_regime.health_education_cess == 2_000.0
    assert res.new_regime.total_tax_liability == 52_000.0


def test_compare_endpoint_and_voice_query():
    payload = FinancialProfileInput(
        financial_year="2024-25",
        assessment_year="2025-26",
        age_bracket="below_60",
        income=IncomeDetails(
            gross_salary=1_800_000,
            basic_salary=900_000,
            hra_received=300_000,
            rent_paid=360_000,
            is_metro=True,
            other_income=45_000,
        ),
        deductions=DeductionDetails(
            section_80c=150_000,
            section_80d=25_000,
            section_80ccd_1b=50_000,
            home_loan_interest=0,
        ),
        tds_paid=192_000,
    )
    comp_data = compare_tax_regimes(payload)
    assert comp_data.recommended_regime in ("new", "old")
    assert comp_data.estimated_savings >= 0

    voice_data = query_voice_assistant(
        VoiceQueryRequest(transcript="Which tax regime saves me more money?")
    )
    assert voice_data.intent == "regime_comparison"
    assert voice_data.mode == "deterministic"
    assert "Regime" in voice_data.reply


def test_documents_transcripts_and_report_summary_endpoints():
    docs = list_demo_documents()
    assert docs["is_synthetic"] is True
    assert len(docs["documents"]) >= 1

    transcripts = list_demo_transcripts()
    assert transcripts["is_synthetic"] is True

    summary = get_report_summary()
    assert summary["is_synthetic"] is True
    assert summary["taxpayer"]["pan_masked"] == "ABCDE****F"
