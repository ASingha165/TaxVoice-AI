"""FastAPI entrypoint for the TaxVoice AI backend."""

from typing import Any

from fastapi import APIRouter, FastAPI, File, Header, HTTPException, Query, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.data_loader import load_demo_transcripts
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
from app.session_store import get_session_state, reset_session_state, save_session_state
from app.tax_engine import compare_regimes
from app.voice_assistant import process_voice_query

app = FastAPI(
    title=settings.app_name,
    version="1.3.0",
    description="Voice-first Indian Income Tax preparation and regime comparison API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_origin_regex=settings.cors_origin_regex or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter(prefix=settings.api_prefix)


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    """Return service health metadata."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
    )


@router.get("/profile", tags=["Profile"])
def get_demo_profile(x_session_id: str | None = Header(default=None)) -> dict[str, Any]:
    """Return the active taxpayer financial profile for this session."""
    return get_session_state(x_session_id)["profile"]


@router.put("/profile", tags=["Profile"])
def update_profile(
    payload: FinancialProfileInput,
    x_session_id: str | None = Header(default=None),
) -> dict[str, Any]:
    """Update the active session financial profile after user confirmation."""
    state = get_session_state(x_session_id)
    current = dict(state["profile"])
    current["financial_year"] = payload.financial_year
    current["assessment_year"] = payload.assessment_year
    current["age_bracket"] = payload.age_bracket
    current["is_resident_individual"] = payload.is_resident_individual
    current["income"] = payload.income.model_dump()
    current["deductions"] = payload.deductions.model_dump()
    current["tds_paid"] = payload.tds_paid
    state["profile"] = current
    save_session_state(x_session_id, state)
    return current


@router.post("/profile/reset", tags=["Profile"])
def reset_profile(x_session_id: str | None = Header(default=None)) -> dict[str, Any]:
    """Reset the active session profile and documents to synthetic demo fixtures."""
    return reset_session_state(x_session_id)["profile"]


@router.post("/tax/compare", response_model=RegimeComparisonResponse, tags=["Tax Engine"])
def compare_tax_regimes(payload: FinancialProfileInput) -> RegimeComparisonResponse:
    """Compare New vs Old Indian Income Tax regimes for the given profile."""
    try:
        return compare_regimes(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/voice/query", response_model=VoiceQueryResponse, tags=["Voice Assistant"])
def query_voice_assistant(
    payload: VoiceQueryRequest,
    x_session_id: str | None = Header(default=None),
) -> VoiceQueryResponse:
    """Process a voice or text tax question and extract financial updates."""
    active = FinancialProfileInput(**get_session_state(x_session_id)["profile"])
    try:
        return process_voice_query(payload, active_profile=active)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/documents", tags=["Documents"])
def list_demo_documents(x_session_id: str | None = Header(default=None)) -> dict[str, Any]:
    """Return extracted tax documents for the active session."""
    return {"is_synthetic": True, "documents": get_session_state(x_session_id)["documents"]}


@router.post("/documents/upload", tags=["Documents"])
async def upload_form16_document(
    file: UploadFile = File(...),
    x_session_id: str | None = Header(default=None),
) -> dict[str, Any]:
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

    state = get_session_state(x_session_id)
    state["documents"].insert(0, extracted_doc)
    save_session_state(x_session_id, state)
    return extracted_doc


@router.put("/documents/{doc_id}/confirm", tags=["Documents"])
def confirm_document_fields(
    doc_id: str,
    payload: DocumentConfirmRequest,
    x_session_id: str | None = Header(default=None),
) -> dict[str, Any]:
    """Confirm or correct extracted document fields and optionally update profile."""
    state = get_session_state(x_session_id)
    target = next((d for d in state["documents"] if d["id"] == doc_id), None)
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
        prof = state["profile"]
        prof["income"]["gross_salary"] = payload.gross_salary_inr
        if payload.hra_received_inr > 0:
            prof["income"]["hra_received"] = payload.hra_received_inr
        if payload.section_80c_inr > 0:
            prof["deductions"]["section_80c"] = payload.section_80c_inr
        if payload.section_80d_inr > 0:
            prof["deductions"]["section_80d"] = payload.section_80d_inr
        prof["tds_paid"] = payload.tds_deducted_inr

    save_session_state(x_session_id, state)
    return {"document": target, "profile_updated": payload.apply_to_profile}


@router.delete("/documents", tags=["Documents"])
def clear_documents(x_session_id: str | None = Header(default=None)) -> dict[str, Any]:
    """Delete all session documents for privacy."""
    state = get_session_state(x_session_id)
    state["documents"] = []
    save_session_state(x_session_id, state)
    return {"cleared": True, "documents": []}


@router.get("/voice/transcripts", tags=["Voice Assistant"])
def list_demo_transcripts() -> dict[str, Any]:
    """Return synthetic sample voice transcripts."""
    return load_demo_transcripts()


@router.get("/reports/summary", tags=["Reports"])
def get_report_summary(
    x_session_id: str | None = Header(default=None),
    session_id: str | None = Query(default=None),
) -> dict[str, Any]:
    """Generate a structured tax summary report for the active session profile."""
    profile_data = get_session_state(x_session_id or session_id)["profile"]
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
def download_report_pdf(
    x_session_id: str | None = Header(default=None),
    session_id: str | None = Query(default=None),
) -> Response:
    """Generate and return a downloadable PDF tax computation report."""
    summary = get_report_summary(x_session_id=x_session_id, session_id=session_id)
    pdf_bytes = generate_tax_report_pdf(summary)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="TaxVoice_AI_Tax_Report.pdf"'
        },
    )


app.include_router(router)
