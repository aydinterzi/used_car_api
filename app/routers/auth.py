"""Auth and registration endpoints."""

import secrets
import hashlib
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from app.database import get_db
from app.schemas.responses import RegisterResponse, UsageResponse
from app.middleware.api_key_auth import get_api_key_user
from app.middleware.rate_limiter import get_usage_stats

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: EmailStr


@router.post("/register", response_model=RegisterResponse)
def register(request: RegisterRequest):
    """Register and get a free API key."""
    try:
        db = get_db()
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    raw_key = f"ucar_{secrets.token_urlsafe(32)}"
    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    key_prefix = raw_key[:12]

    try:
        existing = (
            db.table("api_keys")
            .select("id")
            .eq("email", request.email)
            .execute()
        )
        if existing.data and len(existing.data) > 0:
            pass

        db.table("api_keys").insert(
            {
                "key_hash": key_hash,
                "key_prefix": key_prefix,
                "plan": "free",
                "email": request.email,
            }
        ).execute()
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Database error: {str(e)}. Ensure api_keys table exists (run init_db.sql).",
        )

    return RegisterResponse(
        api_key=raw_key,
        plan="free",
        message="Save your API key. It won't be shown again. Use X-API-Key header.",
    )


@router.get("/usage", response_model=UsageResponse)
def get_usage(user=Depends(get_api_key_user)):
    """Get current usage and limits."""
    key_id = str(user["id"])
    stats = get_usage_stats(key_id, user["plan"])
    return UsageResponse(**stats)
