"""Voice and conversational tax query processor with financial entity extraction."""

import re
from typing import Any

from app.models import FinancialProfileInput, VoiceQueryRequest, VoiceQueryResponse
from app.tax_engine import compare_regimes


def _format_inr(amount: float) -> str:
    """Format a number in INR with commas."""
    return f"₹{amount:,.0f}"


def _parse_indian_number(raw_num: str, unit: str | None) -> float:
    val = float(raw_num.replace(",", ""))
    if unit:
        u = unit.lower()
        if u.startswith(("lakh", "lac")):
            val *= 100_000.0
        elif u.startswith(("cr", "crore")):
            val *= 10_000_000.0
        elif u in ("k", "thousand"):
            val *= 1_000.0
    return round(val, 2)


def extract_financial_updates(transcript: str) -> dict[str, Any]:
    """Extract salary, rent, TDS, and deduction figures from natural speech/text."""
    updates: dict[str, Any] = {}

    salary_match = re.search(
        r"(?:salary|ctc|income|earn(?:ing)?)\s*(?:is|of|around|about|:)?\s*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|cr|k|thousand)?",
        transcript,
        flags=re.IGNORECASE,
    )
    if salary_match:
        updates["gross_salary"] = _parse_indian_number(
            salary_match.group(1), salary_match.group(2)
        )

    rent_match = re.search(
        r"rent\s*(?:is|of|paid|:)?\s*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(lakhs?|lacs?|k|thousand)?(?:\s*(?:per\s*month|monthly|/mo))?",
        transcript,
        flags=re.IGNORECASE,
    )
    if rent_match:
        rent_val = _parse_indian_number(rent_match.group(1), rent_match.group(2))
        if re.search(r"per\s*month|monthly|/mo", rent_match.group(0), flags=re.IGNORECASE):
            rent_val *= 12.0
        updates["rent_paid"] = round(rent_val, 2)

    sec80c_match = re.search(
        r"80c\s*(?:is|of|deduction|:)?\s*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(lakhs?|lacs?|k|thousand)?",
        transcript,
        flags=re.IGNORECASE,
    )
    if sec80c_match:
        updates["section_80c"] = _parse_indian_number(
            sec80c_match.group(1), sec80c_match.group(2)
        )

    sec80d_match = re.search(
        r"80d\s*(?:is|of|deduction|:)?\s*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(lakhs?|lacs?|k|thousand)?",
        transcript,
        flags=re.IGNORECASE,
    )
    if sec80d_match:
        updates["section_80d"] = _parse_indian_number(
            sec80d_match.group(1), sec80d_match.group(2)
        )

    tds_match = re.search(
        r"tds\s*(?:is|of|deducted|paid|:)?\s*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(lakhs?|lacs?|k|thousand)?",
        transcript,
        flags=re.IGNORECASE,
    )
    if tds_match:
        updates["tds_paid"] = _parse_indian_number(
            tds_match.group(1), tds_match.group(2)
        )

    return updates


def process_voice_query(
    request: VoiceQueryRequest,
    active_profile: FinancialProfileInput | None = None,
) -> VoiceQueryResponse:
    """Classify user tax intent, extract financial updates, and return grounded guidance."""
    raw_text = request.transcript.strip()
    text = raw_text.lower()
    base_profile = request.profile or active_profile

    extracted = extract_financial_updates(raw_text)
    if extracted:
        if base_profile is None:
            return VoiceQueryResponse(
                intent="financial_extraction",
                reply="I extracted the values shown below, but no verified financial profile is loaded. Please provide your financial year, assessment year, age bracket and residency before I calculate tax.",
                mode="deterministic",
                requires_confirmation=True,
                extracted_updates=extracted,
                follow_up_questions=["Please provide your financial profile details before calculating."],
            )
        preview = base_profile.model_copy(deep=True)
        if "gross_salary" in extracted:
            preview.income.gross_salary = extracted["gross_salary"]
        if "rent_paid" in extracted:
            preview.income.rent_paid = extracted["rent_paid"]
        if "section_80c" in extracted:
            preview.deductions.section_80c = extracted["section_80c"]
        if "section_80d" in extracted:
            preview.deductions.section_80d = extracted["section_80d"]
        if "tds_paid" in extracted:
            preview.tds_paid = extracted["tds_paid"]

        comparison = compare_regimes(preview)
        rec_label = "New Regime" if comparison.recommended_regime == "new" else "Old Regime"
        summary_parts = [f"{k.replace('_', ' ')}: {_format_inr(v)}" for k, v in extracted.items()]
        reply = (
            f"I detected {', '.join(summary_parts)}. Based on that preview, the {rec_label} "
            f"gives an estimated tax of "
            f"{_format_inr(min(comparison.new_regime.total_tax_liability, comparison.old_regime.total_tax_liability))}. "
            f"Please confirm below before I save these values to your Financial Profile."
        )
        follow_ups = [
            "Do you have any Section 80C or 80D deductions to add?",
            "Have you uploaded your Form 16 PDF for TDS verification?",
        ]
        return VoiceQueryResponse(
            intent="financial_extraction",
            reply=reply,
            mode="deterministic",
            requires_confirmation=True,
            extracted_updates=extracted,
            follow_up_questions=follow_ups,
            comparison=comparison,
        )

    if base_profile is None:
        return VoiceQueryResponse(
            intent="profile_required",
            reply="I don't have a confirmed financial profile for this session, so I won't invent figures or estimate your tax. Add your financial details or ask a general tax question.",
            mode="deterministic",
            follow_up_questions=["Would you like to enter your annual salary, financial year and age bracket?"],
        )

    comparison = compare_regimes(base_profile)

    if any(kw in text for kw in ("regime", "old", "new", "save", "better", "compare")):
        rec_label = "New Regime" if comparison.recommended_regime == "new" else "Old Regime"
        reply = (
            f"For FY {comparison.financial_year}, the {rec_label} is recommended for your profile. "
            f"Estimated tax under New Regime is {_format_inr(comparison.new_regime.total_tax_liability)} "
            f"vs {_format_inr(comparison.old_regime.total_tax_liability)} under Old Regime, "
            f"saving you {_format_inr(comparison.estimated_savings)}."
        )
        return VoiceQueryResponse(
            intent="regime_comparison",
            reply=reply,
            mode="deterministic",
            follow_up_questions=[
                "Would you like to simulate adding NPS u/s 80CCD(1B)?",
                "Should I generate your downloadable PDF tax summary?",
            ],
            comparison=comparison,
        )

    if any(kw in text for kw in ("hra", "rent", "house rent")):
        hra = comparison.old_regime.hra_exemption
        reply = (
            f"Under Section 10(13A) of the Old Regime, your eligible HRA exemption is "
            f"{_format_inr(hra)} based on your basic salary and rent paid. "
            f"Note that HRA exemption is not available under the New Regime."
        )
        return VoiceQueryResponse(
            intent="hra_calculation",
            reply=reply,
            mode="deterministic",
            follow_up_questions=["Do you live in a metro city (50% cap) or non-metro (40% cap)?"],
            comparison=comparison,
        )

    if any(kw in text for kw in ("80c", "80d", "deduction", "nps", "80ccd")):
        reply = (
            f"Your eligible Chapter VI-A deductions under the Old Regime total "
            f"{_format_inr(comparison.old_regime.chapter_vi_a_deductions)} "
            f"(80C up to ₹1,50,000, 80D health insurance, and 80CCD(1B) NPS up to ₹50,000). "
            f"The New Regime replaces these with a higher ₹75,000 standard deduction."
        )
        return VoiceQueryResponse(
            intent="deductions_summary",
            reply=reply,
            mode="deterministic",
            follow_up_questions=["Would you like to update your 80C or 80D amounts?"],
            comparison=comparison,
        )

    if any(kw in text for kw in ("refund", "tds", "payable", "owe")):
        rec = (
            comparison.new_regime
            if comparison.recommended_regime == "new"
            else comparison.old_regime
        )
        if rec.refund_due > 0:
            status_msg = f"you are eligible for a refund of {_format_inr(rec.refund_due)}"
        else:
            status_msg = f"your net balance tax payable is {_format_inr(rec.net_tax_payable)}"
        reply = (
            f"Against ₹{base_profile.tds_paid:,.0f} TDS already deducted, {status_msg} "
            f"under the recommended {rec.regime.title()} Regime."
        )
        return VoiceQueryResponse(
            intent="tds_and_refund",
            reply=reply,
            mode="deterministic",
            follow_up_questions=["Have you verified your TDS against Form 16 in Document Center?"],
            comparison=comparison,
        )

    reply = (
        f"I checked your FY {comparison.financial_year} tax profile. "
        f"Your recommended option is the {comparison.recommended_regime.title()} Regime "
        f"with total tax liability of "
        f"{_format_inr(min(comparison.new_regime.total_tax_liability, comparison.old_regime.total_tax_liability))}. "
        f"You can tell me your annual salary, rent, or 80C deductions, or ask about Old vs New Regime."
    )
    return VoiceQueryResponse(
        intent="general_summary",
        reply=reply,
        mode="deterministic",
        follow_up_questions=[
            "Try saying: 'My annual salary is 18 lakh'",
            "Or ask: 'Which tax regime saves me more money?'",
        ],
        comparison=comparison,
    )
