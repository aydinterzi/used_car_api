"""Database connection and Supabase client."""

from supabase import create_client, Client
from app.config import settings


def get_supabase() -> Client:
    """Get Supabase client instance."""
    return create_client(settings.supabase_url, settings.supabase_service_key)


# Singleton for dependency injection
_supabase: Client | None = None


def get_db() -> Client:
    """Get Supabase client (singleton)."""
    global _supabase
    if _supabase is None:
        from app.config import settings
        if not settings.supabase_url or not settings.supabase_service_key:
            raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_KEY must be set")
        _supabase = get_supabase()
    return _supabase
