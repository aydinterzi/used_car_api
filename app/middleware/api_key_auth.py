"""API Key authentication."""

import hashlib
from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader

from app.database import get_db

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def hash_key(key: str) -> str:
    """Hash API key for storage lookup."""
    return hashlib.sha256(key.encode()).hexdigest()


def key_prefix(key: str) -> str:
    """First 8 chars for lookup (key is stored hashed)."""
    return key[:8] if len(key) >= 8 else key


async def get_api_key_user(api_key: str | None = Depends(api_key_header)):
    """Validate API key and return key info (id, plan)."""
    if not api_key or not api_key.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key. Provide X-API-Key header.",
        )
    db = get_db()
    key_hash = hash_key(api_key.strip())
    result = (
        db.table("api_keys")
        .select("id, plan, key_hash")
        .eq("key_hash", key_hash)
        .execute()
    )
    if not result.data or len(result.data) == 0:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key.",
        )
    row = result.data[0]
    return {"id": row["id"], "plan": row["plan"]}
