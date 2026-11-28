"""Voice and conversational tax query processor with financial entity extraction."""

import re
from typing import Any

from app.models import FinancialProfileInput, VoiceQueryRequest, VoiceQueryResponse
from app.tax_engine import compare_regimes
from app.intent_model import classify_intent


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
        r"\b(?:salary|ctc|income|earn(?:ing)?)\s*(?:is|of|around|about|:)?\s*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|cr|k|thousand)?",
        transcript,
        flags=re.IGNORECASE,
    )
    if salary_match:
        updates["gross_salary"] = _parse_indian_number(
            salary_match.group(1), salary_match.group(2)
        )

    rent_match = re.search(
        r"\brent\s*(?:is|of|paid|:)?\s*(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(lakhs?|lacs?|k|thousand)?(?:\s*(?:per\s*month|monthly|/mo))?",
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
    intent = classify_intent(text)
    if re.search(r"\btexas\b", text):
        return VoiceQueryResponse(intent="clarification", reply="Did you mean Indian taxes or the US state of Texas? Please confirm before I answer.")

    # General knowledge is routed before profile extraction or calculation.
    # Sources reviewed 2026-11-28; no live retrieval or external model required.
    if intent == "tax_year_changes" or (re.search(r"\b(?:fy|ay|financial year|assessment year|tax year)\b|\b2026\b", text) and re.search(r"\b(?:change\w*|recent\w*|latest|update\w*|budget|new act|rules)\b", text)):
        return VoiceQueryResponse(
            intent="tax_year_changes",
            reply=("Do you mean FY 2025-26 (AY 2026-27), or Tax Year 2026-27? "
                   "For FY 2025-26, the new-regime nil slab rose to Rs 4 lakh and the resident-individual rebate rose to Rs 60,000 on eligible taxable income up to Rs 12 lakh. "
                   "From 1 April 2026, the Income-tax Act, 2025 introduces the Tax Year terminology; FY 2025-26 returns remain governed by the 1961 Act. "
                   "This calculator does not yet support Tax Year 2026-27 computations. "
                   "Official sources: https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1 and https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/objective-and-scope-new-act"),
            follow_up_questions=["Explain FY 2025-26 new tax slabs", "What is the difference between FY and AY?"],
        )
    if re.search(r"\b(?:difference|meaning|what is|what are|explain)\b", text) and re.search(r"\b(?:fy|ay|financial year|assessment year|tax year)\b", text) and not re.search(r"\b(?:slabs?|rates?|rebate)\b", text):
        return VoiceQueryResponse(
            intent="year_explanation",
            reply=("FY is the period in which income is earned; AY is the following assessment period under the 1961 Act. For example FY 2025-26 maps to AY 2026-27. "
                   "From 1 April 2026 the Income-tax Act, 2025 uses Tax Year instead. Source: https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/objective-and-scope-new-act"),
        )
    if re.search(r"\b(?:87a|rebate)\b", text):
        return VoiceQueryResponse(
            intent="rebate_explanation",
            reply=("Section 87A reduces eligible resident individuals' income tax. Under the new regime for FY 2024-25, the threshold is Rs 7 lakh and maximum rebate Rs 25,000; for FY 2025-26 these are Rs 12 lakh and Rs 60,000. "
                   "Under the old regime the threshold is Rs 5 lakh and cap Rs 12,500. Special-rate income and other eligibility conditions can affect relief. Source: https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1"),
        )
    if re.search(r"\b(?:slabs?|tax rates?)\b", text):
        if re.search(r"2026\s*[-–/]\s*27", text) and not re.search(r"\bay\s*2026", text):
            return VoiceQueryResponse(intent="year_clarification", reply="Do you mean AY 2026-27 (FY 2025-26) or Tax Year 2026-27? The latter is not yet supported by this calculator.")
        if re.search(r"2025\s*[-–/]\s*26|\bay\s*2026", text):
            return VoiceQueryResponse(intent="tax_slabs", reply="FY 2025-26 new regime: up to Rs 4 lakh nil; successive bands up to Rs 8, 12, 16, 20 and 24 lakh at 5%, 10%, 15%, 20% and 25%; above Rs 24 lakh at 30%. These are marginal rates before rebate and cess. Source: https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1")
        return VoiceQueryResponse(intent="year_clarification", reply="Which financial year and regime do you want the slabs for? I support FY 2024-25 and FY 2025-26 calculations.")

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

    if intent == "regime_comparison":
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

    if intent == "hra_calculation":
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

    if intent == "deductions_summary":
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

    if intent == "tds_and_refund":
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

    return VoiceQueryResponse(
        intent="unsupported_question",
        reply="I couldn't identify a supported tax question from that wording. I can explain supported tax-year rules, rebates, compare regimes, or estimate tax using confirmed salary and deductions. Please rephrase your question or specify the financial year and tax topic.",
        follow_up_questions=["Explain FY 2025-26 new tax slabs", "What is Section 87A?"],
    )
