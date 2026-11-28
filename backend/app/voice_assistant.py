"""Voice and conversational tax query processor with 14-field entity extraction."""

import re
from typing import Any

from app.intent_model import classify_intent
from app.models import FinancialProfileInput, VoiceQueryRequest, VoiceQueryResponse
from app.tax_engine import SUPPORTED_FY_MAP, compare_regimes
from app.tax_knowledge import get_knowledge_entry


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


def _is_monthly(phrase: str) -> bool:
    return bool(re.search(r"per\s*month|monthly|/mo\b|\bpm\b", phrase, flags=re.IGNORECASE))


def extract_financial_updates(transcript: str) -> dict[str, Any]:
    """Extract up to 14 financial profile fields from natural speech or text."""
    updates: dict[str, Any] = {}
    num_pat = r"(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|cr|k|thousand)?(?:\s*(?:per\s*month|monthly|/mo|\bpm\b))?"

    basic_match = re.search(rf"\bbasic(?:\s+salary|\s+pay)?\s*(?:is|of|:)?\s*{num_pat}", transcript, re.I)
    if basic_match:
        val = _parse_indian_number(basic_match.group(1), basic_match.group(2))
        if _is_monthly(basic_match.group(0)):
            val *= 12.0
        updates["basic_salary"] = round(val, 2)

    salary_match = re.search(
        rf"\b(?:gross\s+salary|annual\s+salary|salary|ctc|package|earn(?:ing)?)\s*(?:is|of|around|about|:)?\s*{num_pat}",
        transcript,
        re.I,
    )
    if salary_match and not re.search(r"\bbasic\s+salary\b", salary_match.group(0), re.I):
        val = _parse_indian_number(salary_match.group(1), salary_match.group(2))
        if _is_monthly(salary_match.group(0)):
            val *= 12.0
        updates["gross_salary"] = round(val, 2)

    hra_match = re.search(
        rf"\bhra(?:\s+received|\s+allowance)?\s*(?:is|of|:)?\s*{num_pat}",
        transcript,
        re.I,
    )
    if hra_match:
        val = _parse_indian_number(hra_match.group(1), hra_match.group(2))
        if _is_monthly(hra_match.group(0)):
            val *= 12.0
        updates["hra_received"] = round(val, 2)

    rent_match = re.search(
        rf"\brent(?:\s+paid)?\s*(?:is|of|paid|:)?\s*{num_pat}",
        transcript,
        re.I,
    )
    if rent_match:
        val = _parse_indian_number(rent_match.group(1), rent_match.group(2))
        if _is_monthly(rent_match.group(0)):
            val *= 12.0
        updates["rent_paid"] = round(val, 2)

    other_match = re.search(
        rf"\b(?:other\s+income|interest\s+income|fd\s+interest|savings\s+interest)\s*(?:is|of|:)?\s*{num_pat}",
        transcript,
        re.I,
    )
    if other_match:
        updates["other_income"] = _parse_indian_number(other_match.group(1), other_match.group(2))

    sec80c_match = re.search(rf"\b80c\s*(?:deduction\s+)?(?:to|is|of|:)?\s*{num_pat}", transcript, re.I)
    if sec80c_match:
        updates["section_80c"] = _parse_indian_number(sec80c_match.group(1), sec80c_match.group(2))

    sec80d_match = re.search(
        rf"\b(?:80d|health\s+insurance|medical\s+insurance)(?:\s+health\s+insurance)?\s*(?:premium\s+|deduction\s+)?(?:to|is|of|:)?\s*{num_pat}",
        transcript,
        re.I,
    )
    if sec80d_match:
        updates["section_80d"] = _parse_indian_number(sec80d_match.group(1), sec80d_match.group(2))

    nps_match = re.search(
        rf"\b(?:80ccd(?:\(1b\))?|nps(?:\s+contribution)?)\s*(?:deduction\s+)?(?:is|of|:)?\s*{num_pat}",
        transcript,
        re.I,
    )
    if nps_match:
        updates["section_80ccd_1b"] = _parse_indian_number(nps_match.group(1), nps_match.group(2))

    hl_match = re.search(
        rf"\b(?:home\s+loan\s+interest|housing\s+loan\s+interest|section\s*24\(?b\)?|24b)\s*(?:deduction\s+)?(?:is|of|:)?\s*{num_pat}",
        transcript,
        re.I,
    )
    if hl_match:
        updates["home_loan_interest"] = _parse_indian_number(hl_match.group(1), hl_match.group(2))

    tds_match = re.search(
        rf"\b(?:tds|tax\s+deducted)\s*(?:paid\s+|deducted\s+)?(?:is|of|:)?\s*{num_pat}",
        transcript,
        re.I,
    )
    if tds_match:
        updates["tds_paid"] = _parse_indian_number(tds_match.group(1), tds_match.group(2))

    # Categorical / status attributes
    if re.search(r"\b(?:super\s+senior|above\s+80|80\+|age\s*(?:is|of)?\s*(?:8[0-9]|9[0-9]))\b", transcript, re.I):
        updates["age_bracket"] = "above_80"
    elif re.search(r"\b(?:senior\s+citizen|60\s*to\s*80|age\s*(?:is|of)?\s*(?:6[0-9]|7[0-9]))\b", transcript, re.I):
        updates["age_bracket"] = "60_to_80"
    elif re.search(r"\b(?:below\s+60|under\s+60)\b", transcript, re.I):
        updates["age_bracket"] = "below_60"

    if re.search(r"\b(?:non[-\s]?resident|nri)\b", transcript, re.I):
        updates["is_resident_individual"] = False
    elif re.search(r"\bresident\s+individual\b|\bi\s+am\s+(?:a\s+)?resident\b", transcript, re.I):
        updates["is_resident_individual"] = True

    if re.search(r"\bnon[-\s]?metro\b", transcript, re.I):
        updates["is_metro"] = False
    elif re.search(r"\b(?:metro\s+city|live\s+in\s+(?:mumbai|delhi|bengaluru|bangalore|chennai|kolkata)|in\s+(?:mumbai|delhi|bengaluru|bangalore|chennai|kolkata)|metro)\b", transcript, re.I):
        updates["is_metro"] = True

    fy_match = re.search(r"\bfy\s*(2024[-–]25|2025[-–]26)\b", transcript, re.I)
    if fy_match:
        fy = fy_match.group(1).replace("–", "-")
        updates["financial_year"] = fy
        updates["assessment_year"] = SUPPORTED_FY_MAP[fy]

    return updates


def _apply_extracted_preview(base: FinancialProfileInput, extracted: dict[str, Any]) -> FinancialProfileInput:
    preview = base.model_copy(deep=True)
    for k in ("gross_salary", "basic_salary", "hra_received", "rent_paid", "is_metro", "other_income"):
        if k in extracted:
            setattr(preview.income, k, extracted[k])
    for k in ("section_80c", "section_80d", "section_80ccd_1b", "home_loan_interest"):
        if k in extracted:
            setattr(preview.deductions, k, extracted[k])
    for k in ("tds_paid", "age_bracket", "is_resident_individual", "financial_year", "assessment_year"):
        if k in extracted:
            setattr(preview, k, extracted[k])
    return preview


def _format_update_label(key: str, val: Any) -> str:
    if isinstance(val, bool):
        return f"{key.replace('_', ' ')}: {'Yes' if val else 'No'}"
    if isinstance(val, (int, float)):
        return f"{key.replace('_', ' ')}: {_format_inr(val)}"
    return f"{key.replace('_', ' ')}: {val}"


def _handle_simulation(raw_text: str, text: str, base_profile: FinancialProfileInput | None) -> VoiceQueryResponse:
    if base_profile is None:
        return VoiceQueryResponse(
            intent="tax_saving_simulation",
            reply="To simulate how a salary change or extra investment affects your tax, please confirm your current financial profile first.",
            follow_up_questions=["Enter your annual salary and financial year to run a simulation."],
        )
    before = compare_regimes(base_profile)
    sim = base_profile.model_copy(deep=True)
    amt_match = re.search(r"(?:₹|rs\.?|inr)?\s*([\d,]+(?:\.\d+)?)\s*(lakhs?|lacs?|k|thousand)?", raw_text, re.I)
    delta = _parse_indian_number(amt_match.group(1), amt_match.group(2)) if amt_match else 50_000.0

    if re.search(r"\b(?:salary|income|hike|bonus|earn)\b", text):
        if not amt_match:
            delta = 200_000.0
        sim.income.gross_salary += delta
        after = compare_regimes(sim)
        before_best = min(before.new_regime.total_tax_liability, before.old_regime.total_tax_liability)
        after_best = min(after.new_regime.total_tax_liability, after.old_regime.total_tax_liability)
        diff = round(after_best - before_best, 2)
        reply = (
            f"If your gross salary increases by {_format_inr(delta)} (to {_format_inr(sim.income.gross_salary)}), "
            f"your estimated tax under the recommended {after.recommended_regime.title()} Regime rises by "
            f"{_format_inr(diff)} (from {_format_inr(before_best)} to {_format_inr(after_best)})."
        )
    else:
        sim.deductions.section_80c = min(150_000.0, sim.deductions.section_80c + delta)
        after = compare_regimes(sim)
        old_saving = round(before.old_regime.total_tax_liability - after.old_regime.total_tax_liability, 2)
        reply = (
            f"Investing an additional {_format_inr(delta)} under Section 80C (capped at ₹1,50,000) "
            f"reduces your Old Regime tax by {_format_inr(old_saving)} (to {_format_inr(after.old_regime.total_tax_liability)}). "
            f"Note that 80C deductions do not change New Regime tax ({_format_inr(after.new_regime.total_tax_liability)})."
        )
    return VoiceQueryResponse(
        intent="tax_saving_simulation",
        reply=reply,
        follow_up_questions=["Compare old vs new regime", "How much NPS contribution can I deduct?"],
        comparison=after,
    )


def process_voice_query(
    request: VoiceQueryRequest,
    active_profile: FinancialProfileInput | None = None,
) -> VoiceQueryResponse:
    """Classify user tax intent, extract financial updates, and return grounded guidance."""
    raw_text = request.transcript.strip()
    text = raw_text.lower()
    base_profile = request.profile or active_profile

    if re.search(r"\btexas\b", text):
        return VoiceQueryResponse(
            intent="clarification",
            reply="Did you mean Indian taxes or the US state of Texas? Please confirm before I answer.",
        )

    is_simulation = bool(
        re.search(r"\b(?:what\s+if|what\s+happens|simulate|invest\s+another|if\s+i\s+(?:invest|add|earn)|if\s+my\s+salary\s+increases)\b", text)
    )
    if is_simulation:
        return _handle_simulation(raw_text, text, base_profile)

    extracted = extract_financial_updates(raw_text)
    if extracted and not re.search(r"\b(?:what is|explain|difference|rules?|slabs?|changed?|recent)\b", text):
        if base_profile is None:
            return VoiceQueryResponse(
                intent="financial_extraction",
                reply="I extracted the values shown below, but no verified financial profile is loaded. Please provide your financial year, assessment year, age bracket and residency before I calculate tax.",
                mode="deterministic",
                requires_confirmation=True,
                extracted_updates=extracted,
                follow_up_questions=["Please provide your financial profile details before calculating."],
            )
        preview = _apply_extracted_preview(base_profile, extracted)
        comparison = compare_regimes(preview)
        rec_label = "New Regime" if comparison.recommended_regime == "new" else "Old Regime"
        summary_parts = [_format_update_label(k, v) for k, v in extracted.items()]
        reply = (
            f"I detected {', '.join(summary_parts)}. Based on that preview, the {rec_label} "
            f"gives an estimated tax of "
            f"{_format_inr(min(comparison.new_regime.total_tax_liability, comparison.old_regime.total_tax_liability))}. "
            f"Please confirm below before I save these values to your Financial Profile."
        )
        return VoiceQueryResponse(
            intent="financial_extraction",
            reply=reply,
            mode="deterministic",
            requires_confirmation=True,
            extracted_updates=extracted,
            follow_up_questions=[
                "Do you have any Section 80C or 80D deductions to add?",
                "Have you uploaded your Form 16 PDF for TDS verification?",
            ],
            comparison=comparison,
        )

    intent = classify_intent(text)

    if re.search(r"\b(?:slabs?|tax rates?)\b", text) or re.search(r"\bexplain\s+fy\s+2025[-–]26\b", text):
        if re.search(r"2026\s*[-–/]\s*27", text) and not re.search(r"\bay\s*2026", text):
            return VoiceQueryResponse(
                intent="year_clarification",
                reply="Do you mean AY 2026-27 (FY 2025-26) or Tax Year 2026-27? The latter is not yet supported by this calculator.",
            )
        kb = get_knowledge_entry("tax_slabs")
        return VoiceQueryResponse(
            intent="tax_slabs",
            reply=f"{kb['summary']} Source: {kb['sources'][0]}",
        )

    # Grounded knowledge routes (deterministic, cited, non-hallucinated)
    if intent == "tax_year_changes" or (
        re.search(r"\b(?:fy|ay|financial year|assessment year|tax year|budget)\b|\b2026\b", text)
        and re.search(r"\b(?:change\w*|recent\w*|latest|update\w*|budget|new act|rules?)\b", text)
    ):
        kb = get_knowledge_entry("tax_year_changes")
        return VoiceQueryResponse(
            intent="tax_year_changes",
            reply=f"{kb['summary']} Official sources: {' and '.join(kb['sources'][:2])}",
            follow_up_questions=["Explain FY 2025-26", "What is the difference between FY and AY?"],
        )

    if intent == "year_explanation" or (
        re.search(r"\b(?:difference|meaning|what is|what are|explain)\b", text)
        and re.search(r"\b(?:fy|ay|financial year|assessment year|tax year)\b", text)
        and not re.search(r"\b(?:slabs?|rates?|rebate|2025-26|2024-25)\b", text)
    ):
        kb = get_knowledge_entry("year_explanation")
        return VoiceQueryResponse(
            intent="year_explanation",
            reply=f"{kb['summary']} Source: {kb['sources'][0]}",
        )

    if intent == "rebate_explanation" or re.search(r"\b(?:87a|rebate)\b", text):
        kb = get_knowledge_entry("section_87a")
        return VoiceQueryResponse(
            intent="rebate_explanation",
            reply=f"{kb['summary']} Source: {kb['sources'][0]}",
        )

    if intent == "nps_deduction" and base_profile is None:
        kb = get_knowledge_entry("section_80ccd_1b")
        return VoiceQueryResponse(intent="nps_deduction", reply=f"{kb['summary']} Source: {kb['sources'][0]}")

    if intent == "home_loan_deduction" or (re.search(r"\bhra\b", text) and re.search(r"\b(?:home\s+loan|housing\s+loan|24b)\b", text)):
        kb = get_knowledge_entry("home_loan_and_hra")
        return VoiceQueryResponse(intent="home_loan_deduction", reply=f"{kb['summary']} Source: {kb['sources'][0]}")

    if intent == "form16_help":
        kb = get_knowledge_entry("tds_and_form16")
        return VoiceQueryResponse(intent="form16_help", reply=f"{kb['summary']} Source: {kb['sources'][0]}")

    if base_profile is None:
        return VoiceQueryResponse(
            intent="profile_required",
            reply="I don't have a confirmed financial profile for this session, so I won't invent figures or estimate your tax. Add your financial details or ask a general tax question.",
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
            follow_up_questions=["Would you like to simulate adding NPS u/s 80CCD(1B)?", "Should I generate your downloadable PDF tax summary?"],
            comparison=comparison,
        )

    if intent == "hra_calculation":
        hra = comparison.old_regime.hra_exemption
        return VoiceQueryResponse(
            intent="hra_calculation",
            reply=f"Under Section 10(13A) of the Old Regime, your eligible HRA exemption is {_format_inr(hra)}. Note that HRA exemption is not available under the New Regime.",
            follow_up_questions=["Do you live in a metro city (50% cap) or non-metro (40% cap)?"],
            comparison=comparison,
        )

    if intent == "deductions_summary":
        return VoiceQueryResponse(
            intent="deductions_summary",
            reply=(
                f"Your eligible Chapter VI-A deductions under the Old Regime total {_format_inr(comparison.old_regime.chapter_vi_a_deductions)} "
                f"(80C up to ₹1,50,000, 80D health insurance, 80CCD(1B) NPS up to ₹50,000, and 24(b) up to ₹2,00,000). "
                f"The New Regime replaces these with a ₹75,000 standard deduction."
            ),
            follow_up_questions=["Would you like to update your 80C or 80D amounts?"],
            comparison=comparison,
        )

    if intent == "nps_deduction":
        kb = get_knowledge_entry("section_80ccd_1b")
        return VoiceQueryResponse(
            intent="nps_deduction",
            reply=f"{kb['summary']} Your profile currently claims {_format_inr(base_profile.deductions.section_80ccd_1b)} under 80CCD(1B).",
            comparison=comparison,
        )

    if intent == "tds_and_refund":
        rec = comparison.new_regime if comparison.recommended_regime == "new" else comparison.old_regime
        status_msg = f"you are eligible for a refund of {_format_inr(rec.refund_due)}" if rec.refund_due > 0 else f"your net balance tax payable is {_format_inr(rec.net_tax_payable)}"
        return VoiceQueryResponse(
            intent="tds_and_refund",
            reply=f"Against ₹{base_profile.tds_paid:,.0f} TDS already deducted, {status_msg} under the recommended {rec.regime.title()} Regime.",
            follow_up_questions=["Have you verified your TDS against Form 16 in Document Center?"],
            comparison=comparison,
        )

    if intent == "salary_and_income":
        rec = comparison.new_regime if comparison.recommended_regime == "new" else comparison.old_regime
        return VoiceQueryResponse(
            intent="salary_and_income",
            reply=f"Your gross total income is {_format_inr(rec.gross_total_income)} and your taxable income under the recommended {rec.regime.title()} Regime is {_format_inr(rec.taxable_income)}.",
            comparison=comparison,
        )

    return VoiceQueryResponse(
        intent="unsupported_question",
        reply="I couldn't identify a supported tax question from that wording. I can explain supported tax-year rules, rebates, compare regimes, or estimate tax using confirmed salary and deductions. Please rephrase your question or specify the financial year and tax topic.",
        follow_up_questions=["Explain FY 2025-26", "What is Section 87A?"],
    )
