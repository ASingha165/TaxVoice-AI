"""Stage 3 QA: 50+ conversational stress tests, holdout NLP checks, and tax boundaries."""

import pytest
from pydantic import ValidationError

from app.intent_model import TRAINING, classify_intent
from app.main import (
    get_demo_profile,
    query_voice_assistant,
    reset_profile,
    update_profile,
)
from app.models import (
    DeductionDetails,
    FinancialProfileInput,
    IncomeDetails,
    VoiceQueryRequest,
)
from app.tax_engine import compare_regimes, compute_hra_exemption
from app.voice_assistant import process_voice_query
from tests.eval_nlp import evaluate_all


def test_stage3_nlp_holdout_and_zero_leakage():
    res = evaluate_all()
    assert res["eval_set"]["train_eval_overlap"] == 0
    assert res["holdout_set"]["train_eval_overlap"] == 0
    assert res["eval_holdout_overlap"] == 0
    assert res["eval_set"]["accuracy"] >= 0.90
    assert res["eval_set"]["macro_f1"] >= 0.90
    assert res["holdout_set"]["accuracy"] >= 0.90
    assert res["holdout_set"]["macro_f1"] >= 0.90
    assert res["holdout_set"]["unsupported_rejection_rate"] == 1.0


@pytest.mark.parametrize(
    "utterance",
    [
        "what is the weather in Pune",
        "what is the current gold price",
        "what is the current time",
        "who won the cricket match",
        "tell me a joke",
        "how to reset my router",
        "calculate my US federal tax",
        "how is GST filed for retail",
    ],
)
def test_no_current_or_rent_substring_false_positives(utterance):
    assert classify_intent(utterance) == "unsupported_question"


# 50+ diverse conversational stress sequences
CONVERSATIONAL_SEQUENCES = [
    ("What are the current tax changes?", True, "tax_year_changes", False),
    ("What changed recently in taxes?", True, "tax_year_changes", False),
    ("What changed recently in Texas?", True, "clarification", False),
    ("Texas tax slabs please", True, "clarification", False),
    ("Explain FY 2025-26.", True, "tax_slabs", False),
    ("What is the difference between FY and AY?", True, "year_explanation", False),
    ("What is Tax Year 2026-27?", True, "year_explanation", False),
    ("Show slabs for Tax Year 2026-27", True, "year_clarification", False),
    ("What is Section 87A?", True, "rebate_explanation", False),
    ("Can NRIs claim 87A rebate?", True, "rebate_explanation", False),
    ("Can I claim HRA and home loan deductions together?", True, "home_loan_deduction", False),
    ("Why is the old regime better for me?", True, "regime_comparison", False),
    ("How much tax do I owe?", True, "tds_and_refund", False),
    ("How much NPS contribution can I deduct?", True, "nps_deduction", False),
    ("What happens if my salary increases?", True, "tax_saving_simulation", False),
    ("What happens if I invest another ₹50,000?", True, "tax_saving_simulation", False),
    ("If my salary increases by 3 lakh what is my tax?", True, "tax_saving_simulation", False),
    ("Simulate adding 50000 to 80C deductions", True, "tax_saving_simulation", False),
    ("What happens if I invest 50k more?", True, "tax_saving_simulation", False),
    ("My annual salary is 20 lakh and 80C is 1.5 lakh", True, "financial_extraction", True),
    ("Salary is 150000 per month and rent is 25000 per month", True, "financial_extraction", True),
    ("Basic pay is 8 lakh, HRA is 3 lakh, TDS is 1.5 lakh", True, "financial_extraction", True),
    ("Actually my salary is 22 lakh, not 20 lakh", True, "financial_extraction", True),
    ("Update my 80D health insurance premium to 35000", True, "financial_extraction", True),
    ("NPS contribution is 50000 and home loan interest is 2 lakh", True, "financial_extraction", True),
    ("I am a senior citizen living in Mumbai", True, "financial_extraction", True),
    ("I am a non-resident NRI for FY 2025-26", True, "financial_extraction", True),
    ("I live in a non-metro city and rent is 18000 per month", True, "financial_extraction", True),
    ("Other income is 65000 from FD interest", True, "financial_extraction", True),
    ("How do I upload my Form 16 PDF?", True, "form16_help", False),
    ("My Form 16 is scanned", True, "form16_help", False),
    ("What is my taxable income?", True, "salary_and_income", False),
    ("Show my deductions", True, "deductions_summary", False),
    ("Calculate my HRA", True, "hra_calculation", False),
    ("What is my refund?", True, "tds_and_refund", False),
    ("Compare tax regimes", True, "regime_comparison", False),
    ("What is the weather today?", True, "unsupported_question", False),
    ("Tell me a joke", True, "unsupported_question", False),
    ("Which stocks should I buy?", True, "unsupported_question", False),
    ("How do I file GST?", True, "unsupported_question", False),
    # Without profile loaded:
    ("Compare tax regimes", False, "profile_required", False),
    ("How much tax do I owe?", False, "profile_required", False),
    ("Calculate my HRA", False, "profile_required", False),
    ("What is my refund?", False, "profile_required", False),
    ("My annual salary is 18 lakh", False, "financial_extraction", True),
    ("What happens if my salary increases?", False, "tax_saving_simulation", False),
    ("What are the current tax changes?", False, "tax_year_changes", False),
    ("What changed recently in Texas?", False, "clarification", False),
    ("What is Section 87A?", False, "rebate_explanation", False),
    ("What is the difference between FY and AY?", False, "year_explanation", False),
]


@pytest.mark.parametrize("utterance,with_profile,expected_intent,expect_confirm", CONVERSATIONAL_SEQUENCES)
def test_50_conversational_stress_sequences(utterance, with_profile, expected_intent, expect_confirm):
    sid = "stress-session"
    reset_profile(x_session_id=sid)
    before = get_demo_profile(x_session_id=sid)
    profile = FinancialProfileInput(**before) if with_profile else None

    resp = process_voice_query(VoiceQueryRequest(transcript=utterance), active_profile=profile)
    assert resp.intent == expected_intent
    assert resp.requires_confirmation is expect_confirm
    assert resp.reply

    # Simulations and queries must NEVER mutate the saved session profile
    after = get_demo_profile(x_session_id=sid)
    assert after == before


def test_tax_engine_boundary_and_validation_cases():
    # Invalid negative inputs rejected by Pydantic
    with pytest.raises(ValidationError):
        IncomeDetails(gross_salary=-1)
    with pytest.raises(ValidationError):
        DeductionDetails(section_80c=-100)

    # FY/AY mismatch rejected by tax engine
    with pytest.raises(ValueError):
        compare_regimes(
            FinancialProfileInput(
                financial_year="2024-25",
                assessment_year="2026-27",
                income=IncomeDetails(gross_salary=1_000_000),
            )
        )

    # Unsupported FY rejected
    with pytest.raises(ValueError):
        compare_regimes(
            FinancialProfileInput(
                financial_year="2026-27",
                assessment_year="2027-28",
                income=IncomeDetails(gross_salary=1_000_000),
            )
        )

    # HRA edge cases: zero basic or zero rent -> 0
    assert compute_hra_exemption(
        FinancialProfileInput(income=IncomeDetails(gross_salary=1_000_000, basic_salary=0, hra_received=100_000, rent_paid=200_000))
    ) == 0.0
    assert compute_hra_exemption(
        FinancialProfileInput(income=IncomeDetails(gross_salary=1_000_000, basic_salary=500_000, hra_received=100_000, rent_paid=0))
    ) == 0.0
    # Non-metro 40% cap: min(250k, 40% of 500k=200k, 300k-50k=250k) = 200k
    assert compute_hra_exemption(
        FinancialProfileInput(income=IncomeDetails(gross_salary=1_000_000, basic_salary=500_000, hra_received=250_000, rent_paid=300_000, is_metro=False))
    ) == 200_000.0

    # TDS refund vs payable boundary
    res = compare_regimes(
        FinancialProfileInput(
            financial_year="2024-25",
            assessment_year="2025-26",
            income=IncomeDetails(gross_salary=1_075_000),
            tds_paid=60_000,
        )
    )
    assert res.new_regime.total_tax_liability == 52_000.0
    assert res.new_regime.refund_due == 8_000.0
    assert res.new_regime.net_tax_payable == 0.0
