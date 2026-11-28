"""FastAPI entrypoint for the TaxVoice AI backend."""

from typing import Any

from fastapi import APIRouter, FastAPI, File, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.data_loader import load_demo_documents, load_demo_profile, load_demo_transcripts
from app.document_parser import extract_form16_from_bytes
from app.models import (
    DocumentConfirmRequest,
    FinancialProfileInput,
    HealthResponse,
    RegimeComparisonResponse,
    VoiceQueryRequest,
    VoiceQueryResponse,
)
from app.pdf_report import generate_tax_report_pdf
from app.tax_engine import compare_regimes
from app.voice_assistant import process_voice_query

app = FastAPI(
    title=settings.app_name,
    version="1.1.0",
    description="Voice-first Indian Income Tax preparation and regime comparison API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter(prefix=settings.api_prefix)

# In-memory session state initialized from synthetic demo fixtures (no real PII stored on disk)
_SESSION_STATE: dict[str, Any] = {
    "profile": load_demo_profile(),
    "documents": load_demo_documents()["documents"],
}


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    """Return service health metadata."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
    )


@router.get("/profile", tags=["Profile"])
def get_demo_profile() -> dict[str, Any]:
    """Return the active taxpayer financial profile (starts as synthetic demo)."""
    return _SESSION_STATE["profile"]


@router.put("/profile", tags=["Profile"])
def update_profile(payload: FinancialProfileInput) -> dict[str, Any]:
    """Update the active session financial profile after user confirmation."""
    current = dict(_SESSION_STATE["profile"])
    current["financial_year"] = payload.financial_year
    current["assessment_year"] = payload.assessment_year
    current["age_bracket"] = payload.age_bracket
    current["income"] = payload.income.model_dump()
    current["deductions"] = payload.deductions.model_dump()
    current["tds_paid"] = payload.tds_paid
    _SESSION_STATE["profile"] = current
    return current


@router.post("/profile/reset", tags=["Profile"])
def reset_profile() -> dict[str, Any]:
    """Reset the active session profile and documents to synthetic demo fixtures."""
    _SESSION_STATE["profile"] = load_demo_profile()
    _SESSION_STATE["documents"] = load_demo_documents()["documents"]
    return _SESSION_STATE["profile"]


@router.post("/tax/compare", response_model=RegimeComparisonResponse, tags=["Tax Engine"])
def compare_tax_regimes(payload: FinancialProfileInput) -> RegimeComparisonResponse:
    """Compare New vs Old Indian Income Tax regimes for the given profile."""
    return compare_regimes(payload)


@router.post("/voice/query", response_model=VoiceQueryResponse, tags=["Voice Assistant"])
def query_voice_assistant(payload: VoiceQueryRequest) -> VoiceQueryResponse:
    """Process a voice or text tax question and extract financial updates."""
    active = FinancialProfileInput(**_SESSION_STATE["profile"])
    return process_voice_query(payload, active_profile=active)


@router.get("/documents", tags=["Documents"])
def list_demo_documents() -> dict[str, Any]:
    """Return extracted tax documents for the active session."""
    return {"is_synthetic": True, "documents": _SESSION_STATE["documents"]}


@router.post("/documents/upload", tags=["Documents"])
async def upload_form16_document(file: UploadFile = File(...)) -> dict[str, Any]:
    """Upload a Form 16 PDF, extract structured fields via PyMuPDF, and clean up temp files."""
    filename = file.filename or "uploaded.pdf"
    if file.content_type and file.content_type not in (
        "application/pdf",
        "application/x-pdf",
        "application/octet-stream",
    ):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    content = await file.read()
    try:
        extracted_doc = extract_form16_from_bytes(content, filename)
    except OverflowError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    _SESSION_STATE["documents"].insert(0, extracted_doc)
    return extracted_doc


@router.put("/documents/{doc_id}/confirm", tags=["Documents"])
def confirm_document_fields(doc_id: str, payload: DocumentConfirmRequest) -> dict[str, Any]:
    """Confirm or correct extracted document fields and optionally update profile."""
    target = next((d for d in _SESSION_STATE["documents"] if d["id"] == doc_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Document not found.")

    target["issuer"] = payload.issuer
    target["status"] = "Verified"
    target["requires_confirmation"] = False
    target["extracted_fields"] = {
        **target.get("extracted_fields", {}),
        "gross_salary_inr": payload.gross_salary_inr,
        "tds_deducted_inr": payload.tds_deducted_inr,
        "hra_received_inr": payload.hra_received_inr,
        "section_80c_inr": payload.section_80c_inr,
        "section_80d_inr": payload.section_80d_inr,
    }

    if payload.apply_to_profile:
        prof = _SESSION_STATE["profile"]
        prof["income"]["gross_salary"] = payload.gross_salary_inr
        if payload.hra_received_inr > 0:
            prof["income"]["hra_received"] = payload.hra_received_inr
        if payload.section_80c_inr > 0:
            prof["deductions"]["section_80c"] = payload.section_80c_inr
        if payload.section_80d_inr > 0:
            prof["deductions"]["section_80d"] = payload.section_80d_inr
        prof["tds_paid"] = payload.tds_deducted_inr

    return {"document": target, "profile_updated": payload.apply_to_profile}


@router.delete("/documents", tags=["Documents"])
def clear_documents() -> dict[str, Any]:
    """Delete all session documents for privacy."""
    _SESSION_STATE["documents"] = []
    return {"cleared": True, "documents": []}


@router.get("/voice/transcripts", tags=["Voice Assistant"])
def list_demo_transcripts() -> dict[str, Any]:
    """Return synthetic sample voice transcripts."""
    return load_demo_transcripts()


@router.get("/reports/summary", tags=["Reports"])
def get_report_summary() -> dict[str, Any]:
    """Generate a structured tax summary report for the active profile."""
    profile_data = _SESSION_STATE["profile"]
    profile = FinancialProfileInput(**profile_data)
    comparison = compare_regimes(profile)
    return {
        "is_synthetic": profile_data.get("is_synthetic", True),
        "taxpayer": {
            "full_name": profile_data.get("full_name", "Taxpayer (Demo)"),
            "pan_masked": profile_data.get("pan_masked", "ABCDE****F"),
            "itr_form": profile_data.get("itr_form", "ITR-1"),
        },
        "comparison": comparison.model_dump(),
    }


@router.get("/reports/pdf", tags=["Reports"])
def download_report_pdf() -> Response:
    """Generate and return a downloadable PDF tax computation report."""
    summary = get_report_summary()
    pdf_bytes = generate_tax_report_pdf(summary)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="TaxVoice_AI_Tax_Report.pdf"'
        },
    )


app.include_router(router)
