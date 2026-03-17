"""Price history endpoint."""

from fastapi import APIRouter, Depends, Query
from app.database import get_db
from app.schemas.responses import PriceHistoryResponse, PriceHistoryItem
from app.middleware.api_key_auth import get_api_key_user
from app.middleware.rate_limiter import check_rate_limit, record_request

router = APIRouter(prefix="/price-history", tags=["price-history"])


@router.get("", response_model=PriceHistoryResponse)
def get_price_history(
    listing_id: str = Query(..., description="Listing UUID or external_id"),
    user=Depends(get_api_key_user),
):
    """Get price change history for a listing."""
    key_id = str(user["id"])
    check_rate_limit(key_id, user["plan"])
    record_request(key_id)

    db = get_db()
    # Try by UUID first
    listing = db.table("listings").select("id").eq("id", listing_id).execute()
    if not listing.data:
        listing = (
            db.table("listings")
            .select("id")
            .eq("external_id", listing_id)
            .execute()
        )
    if not listing.data:
        return PriceHistoryResponse(listing_id=listing_id, history=[])

    lid = listing.data[0]["id"]
    ph = (
        db.table("price_history")
        .select("price, timestamp")
        .eq("listing_id", lid)
        .order("timestamp", desc=False)
        .execute()
    )
    history = [
        PriceHistoryItem(price=float(r["price"]), timestamp=r["timestamp"])
        for r in (ph.data or [])
    ]
    return PriceHistoryResponse(listing_id=listing_id, history=history)
