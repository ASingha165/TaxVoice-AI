"""Pydantic data models for TaxVoice AI API requests and responses."""

from typing import Any, Literal
from pydantic import BaseModel, Field


class IncomeDetails(BaseModel):
    """Annual income components in INR."""

    gross_salary: float = Field(ge=0, description="Total gross salary in INR")
    basic_salary: float = Field(ge=0, default=0, description="Basic salary component in INR")
    hra_received: float = Field(ge=0, default=0, description="HRA received from employer in INR")
    rent_paid: float = Field(ge=0, default=0, description="Annual house rent paid in INR")
    is_metro: bool = Field(default=True, description="True if residing in a metro city")
    other_income: float = Field(ge=0, default=0, description="Interest and other income in INR")


class DeductionDetails(BaseModel):
    """Eligible Chapter VI-A and housing loan deductions in INR."""

    section_80c: float = Field(ge=0, default=0, description="Section 80C investments (cap ₹1,50,000)")
    section_80d: float = Field(ge=0, default=0, description="Section 80D health insurance")
    section_80ccd_1b: float = Field(ge=0, default=0, description="NPS contribution under 80CCD(1B) (cap ₹50,000)")
    home_loan_interest: float = Field(ge=0, default=0, description="Section 24(b) interest (cap ₹2,00,000)")


class FinancialProfileInput(BaseModel):
    """Input payload for tax calculation and regime comparison."""

    financial_year: str = Field(default="2024-25")
    assessment_year: str = Field(default="2025-26")
    age_bracket: Literal["below_60", "60_to_80", "above_80"] = Field(default="below_60")
    is_resident_individual: bool = Field(default=True, description="Resident individual for Section 87A rebate eligibility; verify before relying on estimates")
    income: IncomeDetails
    deductions: DeductionDetails = Field(default_factory=DeductionDetails)
    tds_paid: float = Field(ge=0, default=0, description="TDS already deducted in INR")


class RegimeBreakdown(BaseModel):
    """Computed tax breakdown for a single tax regime."""

    regime: Literal["new", "old"]
    gross_total_income: float
    standard_deduction: float
    hra_exemption: float
    chapter_vi_a_deductions: float
    taxable_income: float
    slab_tax: float
    rebate_87a: float
    health_education_cess: float
    total_tax_liability: float
    net_tax_payable: float
    refund_due: float


class RegimeComparisonResponse(BaseModel):
    """Side-by-side comparison of New vs Old tax regimes."""

    financial_year: str
    assessment_year: str
    recommended_regime: Literal["new", "old"]
    estimated_savings: float
    new_regime: RegimeBreakdown
    old_regime: RegimeBreakdown
    disclosures: list[str] = Field(default_factory=list)


class VoiceQueryRequest(BaseModel):
    """User query sent from the Voice Assistant UI."""

    transcript: str = Field(min_length=1, max_length=2000)
    profile: FinancialProfileInput | None = None


class VoiceQueryResponse(BaseModel):
    """Assistant response with extracted updates, follow-ups, and calculation snapshot."""

    intent: str
    reply: str
    mode: Literal["deterministic", "llm"] = "deterministic"
    requires_confirmation: bool = False
    extracted_updates: dict[str, Any] = Field(default_factory=dict)
    follow_up_questions: list[str] = Field(default_factory=list)
    comparison: RegimeComparisonResponse | None = None


class DocumentConfirmRequest(BaseModel):
    """Validated and user-corrected fields from an extracted Form 16 document."""

    issuer: str = Field(min_length=1, max_length=120)
    gross_salary_inr: float = Field(ge=0)
    tds_deducted_inr: float = Field(ge=0, default=0)
    hra_received_inr: float = Field(ge=0, default=0)
    section_80c_inr: float = Field(ge=0, default=0)
    section_80d_inr: float = Field(ge=0, default=0)
    apply_to_profile: bool = True


class HealthResponse(BaseModel):
    """Service health status."""

    status: str
    service: str
    environment: str
