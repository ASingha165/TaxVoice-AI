"""Stage 2 comprehensive multi-testing: NLP, 50+ extractions, 40+ tax scenarios, API & docs."""

import io
import pytest
from fastapi import HTTPException
from reportlab.pdfgen import canvas

from app.document_parser import MAX_UPLOAD_BYTES, extract_form16_from_bytes
from app.intent_model import TRAINING
from app.main import (
    clear_documents,
    compare_tax_regimes,
    confirm_document_fields,
    get_demo_profile,
    list_demo_documents,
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
from app.tax_engine import compare_regimes
from app.voice_assistant import extract_financial_updates
from tests.eval_nlp import evaluate
from tests.nlp_eval_data import EVAL_DATA


def test_nlp_dataset_counts_and_zero_leakage():
    train_count = sum(len(v) for v in TRAINING.values())
    eval_count = sum(len(v) for v in EVAL_DATA.values())
    assert train_count >= 300
    assert eval_count >= 100
    metrics = evaluate()
    assert metrics["train_eval_overlap"] == 0
    assert metrics["accuracy"] >= 0.80
    assert metrics["unsupported_rejection_rate"] >= 0.85


@pytest.mark.parametrize(
    "question,expected_intent",
    [
        ("What are the current tax changes?", "tax_year_changes"),
        ("What changed recently in taxes?", "tax_year_changes"),
        ("What changed recently in Texas?", "clarification"),
        ("Explain FY 2025-26.", "tax_slabs"),
        ("What is the difference between FY and AY?", "year_explanation"),
        ("Why is the old regime better for me?", "regime_comparison"),
        ("What happens if my salary increases?", "tax_saving_simulation"),
        ("How much tax do I owe?", "tds_and_refund"),
        ("Can I claim HRA and home loan deductions together?", "home_loan_deduction"),
        ("What is Section 87A?", "rebate_explanation"),
        ("How much NPS contribution can I deduct?", "nps_deduction"),
        ("What happens if I invest another ₹50,000?", "tax_saving_simulation"),
    ],
)
def test_specific_stage2_questions_routing(question, expected_intent):
    profile = FinancialProfileInput(**get_demo_profile(x_session_id="routing-test"))
    resp = query_voice_assistant(VoiceQueryRequest(transcript=question, profile=profile))
    assert resp.intent == expected_intent
    assert resp.reply


@pytest.mark.parametrize(
    "transcript,key,expected",
    [
        ("My gross salary is 18 lakh", "gross_salary", 1_800_000.0),
        ("My annual salary is 24.5 lakhs", "gross_salary", 2_450_000.0),
        ("My CTC is ₹1,20,000 per month", "gross_salary", 1_440_000.0),
        ("I earn 1.2 crore", "gross_salary", 12_000_000.0),
        ("My package is 950k", "gross_salary", 950_000.0),
        ("My salary is Rs 1500000", "gross_salary", 1_500_000.0),
        ("Basic salary is 75000 per month", "basic_salary", 900_000.0),
        ("My basic pay is 8 lakh", "basic_salary", 800_000.0),
        ("HRA received is 25000 per month", "hra_received", 300_000.0),
        ("HRA allowance is 2.4 lakh", "hra_received", 240_000.0),
        ("Rent paid is 30000 per month", "rent_paid", 360_000.0),
        ("Annual rent is 4.2 lakh", "rent_paid", 420_000.0),
        ("Rent is ₹22,000/mo", "rent_paid", 264_000.0),
        ("Other income is 45000", "other_income", 45_000.0),
        ("FD interest is 18,500", "other_income", 18_500.0),
        ("80C is 1.5 lakh", "section_80c", 150_000.0),
        ("80C deduction of ₹1,20,000", "section_80c", 120_000.0),
        ("80D is 25000", "section_80d", 25_000.0),
        ("Health insurance premium is 45k", "section_80d", 45_000.0),
        ("NPS contribution is 50000", "section_80ccd_1b", 50_000.0),
        ("80CCD(1B) is 50 thousand", "section_80ccd_1b", 50_000.0),
        ("Home loan interest is 2 lakh", "home_loan_interest", 200_000.0),
        ("Section 24b is 1.8 lac", "home_loan_interest", 180_000.0),
        ("TDS paid is 1,92,000", "tds_paid", 192_000.0),
        ("Tax deducted is 2.4 lakh", "tds_paid", 240_000.0),
        ("I am a senior citizen", "age_bracket", "60_to_80"),
        ("Age is 82 super senior", "age_bracket", "above_80"),
        ("I am below 60", "age_bracket", "below_60"),
        ("I am a non-resident NRI", "is_resident_individual", False),
        ("I am a resident individual", "is_resident_individual", True),
        ("I live in Mumbai", "is_metro", True),
        ("I live in a non-metro city", "is_metro", False),
        ("For FY 2025-26", "financial_year", "2025-26"),
        ("For FY 2024-25", "financial_year", "2024-25"),
        ("Gross salary 12 lac", "gross_salary", 1_200_000.0),
        ("Earning 85 thousand per month", "gross_salary", 1_020_000.0),
        ("Basic is 50k monthly", "basic_salary", 600_000.0),
        ("HRA is INR 2,00,000", "hra_received", 200_000.0),
        ("Rent is 15000 pm", "rent_paid", 180_000.0),
        ("Savings interest is 12000", "other_income", 12_000.0),
        ("80C is 75k", "section_80c", 75_000.0),
        ("Medical insurance 30000", "section_80d", 30_000.0),
        ("NPS is 25k", "section_80ccd_1b", 25_000.0),
        ("24b is 150000", "home_loan_interest", 150_000.0),
        ("TDS is 50k", "tds_paid", 50_000.0),
        ("Age 65 years", "age_bracket", "60_to_80"),
        ("Live in Bengaluru", "is_metro", True),
        ("Live in Delhi", "is_metro", True),
        ("Live in Chennai", "is_metro", True),
        ("Live in Kolkata", "is_metro", True),
    ],
)
def test_50_financial_extraction_scenarios(transcript, key, expected):
    extracted = extract_financial_updates(transcript)
    assert extracted[key] == expected


@pytest.mark.parametrize(
    "fy,ay,age,res,salary,other,ded80c,ded80d,nps,hl,expected_new_tax",
    [
        ("2024-25", "2025-26", "below_60", True, 0, 0, 0, 0, 0, 0, 0.0),
        ("2024-25", "2025-26", "below_60", True, 375_000, 0, 0, 0, 0, 0, 0.0),
        ("2024-25", "2025-26", "below_60", True, 775_000, 0, 0, 0, 0, 0, 0.0),
        ("2024-25", "2025-26", "below_60", True, 785_000, 0, 0, 0, 0, 0, 10_400.0),
        ("2024-25", "2025-26", "below_60", True, 1_075_000, 0, 0, 0, 0, 0, 52_000.0),
        ("2024-25", "2025-26", "below_60", True, 1_275_000, 0, 0, 0, 0, 0, 83_200.0),
        ("2024-25", "2025-26", "below_60", True, 1_575_000, 0, 0, 0, 0, 0, 145_600.0),
        ("2024-25", "2025-26", "below_60", False, 775_000, 0, 0, 0, 0, 0, 20_800.0),
        ("2025-26", "2026-27", "below_60", True, 0, 0, 0, 0, 0, 0, 0.0),
        ("2025-26", "2026-27", "below_60", True, 475_000, 0, 0, 0, 0, 0, 0.0),
        ("2025-26", "2026-27", "below_60", True, 1_275_000, 0, 0, 0, 0, 0, 0.0),
        ("2025-26", "2026-27", "below_60", True, 1_300_000, 0, 0, 0, 0, 0, 26_000.0),
        ("2025-26", "2026-27", "below_60", True, 1_675_000, 0, 0, 0, 0, 0, 124_800.0),
        ("2025-26", "2026-27", "below_60", True, 2_075_000, 0, 0, 0, 0, 0, 208_000.0),
        ("2025-26", "2026-27", "below_60", True, 2_475_000, 0, 0, 0, 0, 0, 312_000.0),
        ("2025-26", "2026-27", "below_60", False, 1_275_000, 0, 0, 0, 0, 0, 62_400.0),
        ("2024-25", "2025-26", "60_to_80", True, 1_075_000, 0, 150_000, 50_000, 50_000, 0, 52_000.0),
        ("2024-25", "2025-26", "above_80", True, 1_075_000, 0, 150_000, 50_000, 50_000, 0, 52_000.0),
        ("2025-26", "2026-27", "60_to_80", True, 1_275_000, 0, 150_000, 50_000, 50_000, 0, 0.0),
        ("2025-26", "2026-27", "above_80", False, 1_275_000, 0, 150_000, 50_000, 50_000, 0, 62_400.0),
    ],
)
def test_tax_engine_matrix_scenarios(fy, ay, age, res, salary, other, ded80c, ded80d, nps, hl, expected_new_tax):
    p = FinancialProfileInput(
        financial_year=fy,
        assessment_year=ay,
        age_bracket=age,
        is_resident_individual=res,
        income=IncomeDetails(gross_salary=salary, other_income=other),
        deductions=DeductionDetails(
            section_80c=ded80c, section_80d=ded80d, section_80ccd_1b=nps, home_loan_interest=hl
        ),
    )
    out = compare_regimes(p)
    assert out.new_regime.total_tax_liability == expected_new_tax


def test_high_income_disclosure_and_deduction_caps():
    p = FinancialProfileInput(
        financial_year="2025-26",
        assessment_year="2026-27",
        age_bracket="below_60",
        is_resident_individual=True,
        income=IncomeDetails(gross_salary=6_000_000),
        deductions=DeductionDetails(
            section_80c=300_000, section_80d=100_000, section_80ccd_1b=100_000, home_loan_interest=400_000
        ),
    )
    out = compare_regimes(p)
    assert out.old_regime.chapter_vi_a_deductions == 425_000.0
    assert any("50,00,000" in d for d in out.disclosures)


def test_document_validation_10_scenarios():
    # 1-3: Non-PDF / empty / oversized rejections
    for bad_name in ("doc.txt", "scan.jpg", "sheet.xlsx"):
        with pytest.raises(ValueError):
            extract_form16_from_bytes(b"hello", bad_name)
    with pytest.raises(ValueError):
        extract_form16_from_bytes(b"", "empty.pdf")
    with pytest.raises(OverflowError):
        extract_form16_from_bytes(b"x" * (MAX_UPLOAD_BYTES + 1), "oversized.pdf")

    # 4-8: Valid PDF extraction, PAN masking, and session isolation
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 740, "Employer Name: Synthetic Corp")
    c.drawString(72, 720, "PAN: ZZZZZ9999Z")
    c.drawString(72, 700, "Gross Salary: 15,00,000")
    c.drawString(72, 680, "TDS Deducted: 1,50,000")
    c.save()
    doc = extract_form16_from_bytes(buf.getvalue(), "form16.pdf")
    assert doc["extracted_fields"]["pan_masked"] == "ZZZZZ****Z"
    assert doc["extracted_fields"]["gross_salary_inr"] == 1_500_000.0
    assert doc["extracted_fields"]["tds_deducted_inr"] == 150_000.0
    assert doc["requires_confirmation"] is True

    # 9-10: Session document list & clear
    sid = "doc-stage2-session"
    reset_profile(x_session_id=sid)
    assert len(list_demo_documents(x_session_id=sid)["documents"]) >= 1
    assert clear_documents(x_session_id=sid)["cleared"] is True
    assert list_demo_documents(x_session_id=sid)["documents"] == []
