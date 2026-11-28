"""FastAPI entrypoint for the TaxVoice AI backend."""

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.data_loader import load_demo_documents, load_demo_profile, load_demo_transcripts
from app.models import (
    FinancialProfileInput,
    HealthResponse,
    RegimeComparisonResponse,
    VoiceQueryRequest,
    VoiceQueryResponse,
)
from app.tax_engine import compare_regimes
from app.voice_assistant import process_voice_query

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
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


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    """Return service health metadata."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
    )


@router.get("/profile", tags=["Profile"])
def get_demo_profile() -> dict:
    """Return the synthetic demo financial profile."""
    return load_demo_profile()


@router.post("/tax/compare", response_model=RegimeComparisonResponse, tags=["Tax Engine"])
def compare_tax_regimes(payload: FinancialProfileInput) -> RegimeComparisonResponse:
    """Compare New vs Old Indian Income Tax regimes for the given profile."""
    return compare_regimes(payload)


@router.post("/voice/query", response_model=VoiceQueryResponse, tags=["Voice Assistant"])
def query_voice_assistant(payload: VoiceQueryRequest) -> VoiceQueryResponse:
    """Process a voice or text tax question against the user's profile."""
    return process_voice_query(payload)


@router.get("/documents", tags=["Documents"])
def list_demo_documents() -> dict:
    """Return synthetic extracted tax documents."""
    return load_demo_documents()


@router.get("/voice/transcripts", tags=["Voice Assistant"])
def list_demo_transcripts() -> dict:
    """Return synthetic sample voice transcripts."""
    return load_demo_transcripts()


@router.get("/reports/summary", tags=["Reports"])
def get_report_summary() -> dict:
    """Generate a structured tax summary report for the synthetic profile."""
    profile_data = load_demo_profile()
    profile = FinancialProfileInput(**profile_data)
    comparison = compare_regimes(profile)
    return {
        "is_synthetic": True,
        "taxpayer": {
            "full_name": profile_data["full_name"],
            "pan_masked": profile_data["pan_masked"],
            "itr_form": profile_data["itr_form"],
        },
        "comparison": comparison.model_dump(),
    }


app.include_router(router)
