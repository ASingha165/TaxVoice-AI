"""Synthetic demo data loader for local development and evaluation."""

import json
from typing import Any

from app.config import settings


def _load_json(filename: str) -> dict[str, Any]:
    path = settings.synthetic_data_dir / filename
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_demo_profile() -> dict[str, Any]:
    """Return the synthetic financial profile."""
    return _load_json("demo_profile_fy2024_25.json")


def load_demo_documents() -> dict[str, Any]:
    """Return synthetic tax document metadata."""
    return _load_json("demo_documents.json")


def load_demo_transcripts() -> dict[str, Any]:
    """Return synthetic voice assistant transcripts."""
    return _load_json("demo_voice_transcripts.json")
