"""Session storage with optional Upstash/Vercel KV REST persistence and isolated fallback."""

import json
import os
import urllib.error
import urllib.request
from collections import OrderedDict
from copy import deepcopy
from typing import Any

from app.data_loader import load_demo_documents, load_demo_profile

SESSION_TTL_SECONDS = 86_400  # 24 hours
MAX_LOCAL_SESSIONS = 500
_LOCAL_SESSIONS: OrderedDict[str, dict[str, Any]] = OrderedDict()


def _kv_config() -> tuple[str, str] | None:
    url = os.getenv("KV_REST_API_URL") or os.getenv("UPSTASH_REDIS_REST_URL")
    token = os.getenv("KV_REST_API_TOKEN") or os.getenv("UPSTASH_REDIS_REST_TOKEN")
    if url and token:
        return url.rstrip("/"), token
    return None


def _default_state() -> dict[str, Any]:
    return {
        "profile": deepcopy(load_demo_profile()),
        "documents": deepcopy(load_demo_documents()["documents"]),
    }


def _normalize_sid(session_id: Any) -> str:
    raw = session_id if isinstance(session_id, str) else "default"
    return raw.strip()[:64] or "default"


def get_session_state(session_id: Any) -> dict[str, Any]:
    """Load isolated session state from KV store if configured, else local memory."""
    sid = _normalize_sid(session_id)
    kv = _kv_config()
    if kv:
        url, token = kv
        req = urllib.request.Request(
            f"{url}/get/taxvoice:session:{sid}",
            headers={"Authorization": f"Bearer {token}"},
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                raw_val = payload.get("result")
                if isinstance(raw_val, str):
                    return json.loads(raw_val)
        except Exception:
            pass

    if sid in _LOCAL_SESSIONS:
        _LOCAL_SESSIONS.move_to_end(sid)
        return _LOCAL_SESSIONS[sid]

    if len(_LOCAL_SESSIONS) >= MAX_LOCAL_SESSIONS:
        _LOCAL_SESSIONS.popitem(last=False)

    state = _default_state()
    _LOCAL_SESSIONS[sid] = state
    return state


def save_session_state(session_id: Any, state: dict[str, Any]) -> None:
    """Persist isolated session state to KV store if configured, and update local cache."""
    sid = _normalize_sid(session_id)
    _LOCAL_SESSIONS[sid] = state
    _LOCAL_SESSIONS.move_to_end(sid)

    kv = _kv_config()
    if kv:
        url, token = kv
        body = json.dumps(state).encode("utf-8")
        req = urllib.request.Request(
            f"{url}/set/taxvoice:session:{sid}?EX={SESSION_TTL_SECONDS}",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
        )
        try:
            urllib.request.urlopen(req, timeout=5).close()
        except Exception:
            pass


def reset_session_state(session_id: Any) -> dict[str, Any]:
    """Reset session state to synthetic demo defaults."""
    state = _default_state()
    save_session_state(session_id, state)
    return state
