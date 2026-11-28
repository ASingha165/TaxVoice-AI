"""Unit, document intelligence, PDF export, and E2E workflow tests for TaxVoice AI."""

import io
import pytest
from fastapi import HTTPException
from reportlab.pdfgen import canvas

from app.document_parser import MAX_UPLOAD_BYTES, extract_form16_from_bytes
from app.main import (
    app,
    clear_documents,
    compare_tax_regimes,
    confirm_document_fields,
    download_report_pdf,
    get_demo_profile,
    get_report_summary,
    health_check,
    list_demo_documents,
    list_demo_transcripts,
    query_voice_assistant,
    reset_profile,
    update_profile,
)
from app.models import (
    DeductionDetails,
    DocumentConfirmRequest,
    FinancialProfileInput,
    IncomeDetails,
    VoiceQueryRequest,
)
from app.tax_engine import compare_regimes, compute_hra_exemption


def _make_synthetic_form16_pdf() -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 760, "FORM 16 - SYNTHETIC DEMO CERTIFICATE")
    c.drawString(72, 740, "Employer Name: DemoCloud Systems Pvt. Ltd.")
    c.drawString(72, 720, "PAN of Employee: ABCDE1234F")
    c.drawString(72, 700, "Gross Salary: 20,00,000")
    c.drawString(72, 680, "Total Tax Deducted: 2,40,000")
    c.save()
    return buf.getvalue()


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
        "/api/v1/profile/reset",
        "/api/v1/tax/compare",
        "/api/v1/voice/query",
        "/api/v1/documents",
        "/api/v1/documents/upload",
        "/api/v1/reports/summary",
        "/api/v1/reports/pdf",
    }
    assert expected.issubset(paths)


def test_demo_profile_is_synthetic():
    reset_profile()
    body = get_demo_profile()
    assert body["is_synthetic"] is True
    assert body["pan_masked"] == "ABCDE****F"


def test_new_regime_rebate_87a_up_to_7l_taxable():
    profile = FinancialProfileInput(
        income=IncomeDetails(gross_salary=775_000),
        deductions=DeductionDetails(),
    )
    res = compare_regimes(profile)
    assert res.new_regime.taxable_income == 700_000.0
    assert res.new_regime.total_tax_liability == 0.0


def test_old_regime_rebate_87a_and_senior_citizen_slabs():
    profile = FinancialProfileInput(
        age_bracket="60_to_80",
        income=IncomeDetails(gross_salary=550_000),
        deductions=DeductionDetails(),
    )
    res = compare_regimes(profile)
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
    assert compute_hra_exemption(profile) == 270_000.0


def test_cess_4_percent_applied():
    profile = FinancialProfileInput(
        income=IncomeDetails(gross_salary=1_075_000),
        deductions=DeductionDetails(),
    )
    res = compare_regimes(profile)
    assert res.new_regime.slab_tax == 50_000.0
    assert res.new_regime.health_education_cess == 2_000.0
    assert res.new_regime.total_tax_liability == 52_000.0


def test_voice_financial_extraction_and_confirmation():
    reset_profile()
    voice_res = query_voice_assistant(
        VoiceQueryRequest(transcript="My annual salary is 20 lakh")
    )
    assert voice_res.intent == "financial_extraction"
    assert voice_res.requires_confirmation is True
    assert voice_res.extracted_updates["gross_salary"] == 2_000_000.0
    assert len(voice_res.follow_up_questions) >= 1


def test_form16_pdf_extraction_and_security_limits():
    pdf_bytes = _make_synthetic_form16_pdf()
    extracted = extract_form16_from_bytes(pdf_bytes, "synthetic_form16.pdf")
    assert extracted["extracted_fields"]["gross_salary_inr"] == 2_000_000.0
    assert extracted["extracted_fields"]["tds_deducted_inr"] == 240_000.0
    assert extracted["extracted_fields"]["pan_masked"] == "ABCDE****F"

    with pytest.raises(ValueError):
        extract_form16_from_bytes(b"not a pdf", "notes.txt")

    with pytest.raises(OverflowError):
        extract_form16_from_bytes(b"x" * (MAX_UPLOAD_BYTES + 1), "huge.pdf")


def test_end_to_end_workflow_and_pdf_generation():
    reset_profile()
    # 1. Voice extraction preview
    v_res = query_voice_assistant(
        VoiceQueryRequest(transcript="My annual salary is 20 lakh and 80C is 1.5 lakh")
    )
    assert v_res.requires_confirmation is True

    # 2. Confirm profile update
    updated = update_profile(
        FinancialProfileInput(
            income=IncomeDetails(gross_salary=2_000_000, basic_salary=1_000_000),
            deductions=DeductionDetails(section_80c=150_000),
            tds_paid=240_000,
        )
    )
    assert updated["income"]["gross_salary"] == 2_000_000

    # 3. Compare regimes
    comp = compare_tax_regimes(FinancialProfileInput(**updated))
    assert comp.recommended_regime in ("new", "old")
    assert len(comp.disclosures) >= 1

    # 4. Generate downloadable PDF
    pdf_resp = download_report_pdf()
    assert pdf_resp.media_type == "application/pdf"
    assert pdf_resp.body.startswith(b"%PDF-")

    reset_profile()


def test_session_isolation_between_users():
    update_profile(
        FinancialProfileInput(
            income=IncomeDetails(gross_salary=2_500_000, basic_salary=1_250_000),
        ),
        x_session_id="session-alpha",
    )
    alpha = get_demo_profile(x_session_id="session-alpha")
    beta = get_demo_profile(x_session_id="session-beta")
    assert alpha["income"]["gross_salary"] == 2_500_000
    assert beta["income"]["gross_salary"] == 1_800_000


def test_vercel_entrypoint_and_upload_limit():
    import importlib.util
    from pathlib import Path

    assert MAX_UPLOAD_BYTES == 4 * 1024 * 1024
    vercel_entry = Path(__file__).resolve().parents[2] / "api" / "index.py"
    spec = importlib.util.spec_from_file_location("vercel_api_index", vercel_entry)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.app is app


def test_fy_2025_26_new_regime_slabs_and_87a_rebate():
    profile = FinancialProfileInput(
        financial_year="2025-26",
        assessment_year="2026-27",
        income=IncomeDetails(gross_salary=1_275_000),
    )
    result = compare_regimes(profile)
    assert result.new_regime.taxable_income == 1_200_000
    assert result.new_regime.slab_tax == 60_000
    assert result.new_regime.rebate_87a == 60_000
    assert result.new_regime.total_tax_liability == 0


def test_fy_2025_26_new_regime_marginal_relief_above_12_lakh():
    profile = FinancialProfileInput(
        financial_year="2025-26",
        assessment_year="2026-27",
        income=IncomeDetails(gross_salary=1_300_000),
    )
    result = compare_regimes(profile)
    assert result.new_regime.taxable_income == 1_225_000
    assert result.new_regime.slab_tax == 63_750
    assert result.new_regime.rebate_87a == 38_750
    assert result.new_regime.total_tax_liability == 26_000


def test_non_resident_does_not_receive_section_87a_rebate():
    profile = FinancialProfileInput(
        is_resident_individual=False,
        income=IncomeDetails(gross_salary=775_000),
    )
    result = compare_regimes(profile)
    assert result.new_regime.taxable_income == 700_000
    assert result.new_regime.rebate_87a == 0
    assert result.new_regime.total_tax_liability > 0


def test_fy_assessment_year_mismatch_is_rejected():
    profile = FinancialProfileInput(
        financial_year="2025-26",
        assessment_year="2025-26",
        income=IncomeDetails(gross_salary=1_000_000),
    )
    with pytest.raises(ValueError, match="must map to AY 2026-27"):
        compare_regimes(profile)


def test_nonresident_senior_uses_basic_250k_old_regime_exemption():
    profile = FinancialProfileInput(
        age_bracket="above_80",
        is_resident_individual=False,
        income=IncomeDetails(gross_salary=550_000, basic_salary=0),
    )
    result = compare_regimes(profile)
    assert result.old_regime.taxable_income == 500_000
    assert result.old_regime.slab_tax == 12_500
    assert result.old_regime.rebate_87a == 0
    assert any("Non-residents use" in item for item in result.disclosures)


def test_voice_does_not_infer_basic_salary_from_gross_salary():
    from app.voice_assistant import process_voice_query

    profile = FinancialProfileInput(
        income=IncomeDetails(gross_salary=2_000_000, basic_salary=0),
    )
    result = process_voice_query(
        VoiceQueryRequest(transcript="My annual salary is 20 lakh"),
        active_profile=profile,
    )
    assert result.requires_confirmation is True
    assert result.extracted_updates["gross_salary"] == 2_000_000
    assert result.comparison.old_regime.hra_exemption == 0


def test_voice_without_profile_does_not_use_demo_taxpayer_data():
    from app.voice_assistant import process_voice_query

    result = process_voice_query(VoiceQueryRequest(transcript="Which regime is better?"))
    assert result.intent == "profile_required"
    assert result.comparison is None
    assert "won't invent figures" in result.reply


def test_voice_extraction_without_profile_returns_preview_not_calculation():
    from app.voice_assistant import process_voice_query

    result = process_voice_query(
        VoiceQueryRequest(transcript="My annual salary is 18 lakh")
    )
    assert result.requires_confirmation is True
    assert result.extracted_updates["gross_salary"] == 1_800_000
    assert result.comparison is None
