"""Profile-related API endpoints."""

from __future__ import annotations

import copy
import json
import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from jobautopilot.api.schemas import ProfileResponse, ProfileUpdateRequest

log = logging.getLogger(__name__)
router = APIRouter()


def _deep_merge(base: dict, override: dict) -> dict:
    """Deep merge override into base. Dicts recurse, lists replace, scalars overwrite."""
    result = copy.deepcopy(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


@router.get("/profile", response_model=ProfileResponse)
async def get_profile():
    """Read the user profile from profile.json."""
    try:
        from jobautopilot.config import load_env, load_profile

        load_env()
        profile = load_profile()
        return ProfileResponse(**profile)
    except FileNotFoundError:
        return JSONResponse(
            status_code=404,
            content={"error": "profile.json not found. Run: jobautopilot init"},
        )
    except Exception as e:
        log.exception("Error loading profile")
        return JSONResponse(status_code=500, content={"error": str(e)})


@router.put("/profile")
async def update_profile(req: ProfileUpdateRequest):
    """Update the user profile with deep merge (preserves fields not sent)."""
    try:
        from pathlib import Path

        from jobautopilot.config import PROFILE_PATH, load_env

        load_env()

        # Load existing profile
        existing = {}
        if PROFILE_PATH.exists():
            existing = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))

        # Deep merge updates (preserves fields not in the request)
        update_data = req.model_dump(exclude_none=True)
        existing = _deep_merge(existing, update_data)

        # Write back
        PROFILE_PATH.write_text(
            json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        return {"success": True, "message": "Profile updated"}
    except Exception as e:
        log.exception("Error updating profile")
        return JSONResponse(status_code=500, content={"error": str(e)})
