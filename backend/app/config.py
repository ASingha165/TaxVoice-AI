"""Application configuration loaded from environment variables."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parents[2]
SYNTHETIC_DATA_DIR = Path(
    os.getenv("SYNTHETIC_DATA_DIR", str(ROOT_DIR / "data" / "synthetic"))
)


@dataclass(frozen=True)
class Settings:
    """Runtime configuration for the TaxVoice AI backend."""

    app_name: str = os.getenv("APP_NAME", "TaxVoice AI API")
    app_env: str = os.getenv("APP_ENV", "development")
    api_prefix: str = os.getenv("API_PREFIX", "/api/v1")
    cors_origins: tuple[str, ...] = tuple(
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
        ).split(",")
        if origin.strip()
    )
    cors_origin_regex: str = os.getenv(
        "CORS_ORIGIN_REGEX", r"https://.*\.vercel\.app"
    )
    llm_provider: str = os.getenv("LLM_PROVIDER", "deterministic")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    synthetic_data_dir: Path = SYNTHETIC_DATA_DIR


settings = Settings()
