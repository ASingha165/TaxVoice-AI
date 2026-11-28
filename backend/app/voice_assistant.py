"""Voice and conversational tax query processor."""

from app.data_loader import load_demo_profile
from app.models import FinancialProfileInput, VoiceQueryRequest, VoiceQueryResponse
from app.tax_engine import compare_regimes


def _format_inr(amount: float) -> str:
    """Format a number in INR with commas."""
    return f"₹{amount:,.0f}"


def process_voice_query(request: VoiceQueryRequest) -> VoiceQueryResponse:
    """Classify user tax intent and return an accurate, grounded response."""
    text = request.transcript.strip().lower()
    profile = request.profile or FinancialProfileInput(**load_demo_profile())
    comparison = compare_regimes(profile)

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
            f"Against ₹{profile.tds_paid:,.0f} TDS already deducted, {status_msg} "
            f"under the recommended {rec.regime.title()} Regime."
        )
        return VoiceQueryResponse(
            intent="tds_and_refund",
            reply=reply,
            mode="deterministic",
            comparison=comparison,
        )

    reply = (
        f"I checked your FY {comparison.financial_year} tax profile. "
        f"Your recommended option is the {comparison.recommended_regime.title()} Regime "
        f"with total tax liability of "
        f"{_format_inr(min(comparison.new_regime.total_tax_liability, comparison.old_regime.total_tax_liability))}. "
        f"Ask me about Old vs New Regime, HRA exemption, Section 80C/80D, or TDS refunds."
    )
    return VoiceQueryResponse(
        intent="general_summary",
        reply=reply,
        mode="deterministic",
        comparison=comparison,
    )
