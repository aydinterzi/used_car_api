"""Price drops endpoint."""

from fastapi import APIRouter, Depends, Query
from app.database import get_db
from app.schemas.responses import PriceDropsResponse, ListingSummary
from app.middleware.api_key_auth import get_api_key_user
from app.middleware.rate_limiter import check_rate_limit, record_request

router = APIRouter(prefix="/price-drops", tags=["price-drops"])


def _listing_to_summary(r: dict) -> ListingSummary:
    return ListingSummary(
        id=str(r["id"]),
        title=r.get("title") or "",
        brand=r.get("brand") or "",
        model=r.get("model") or "",
        year=r.get("year"),
        km=r.get("km"),
        price=float(r.get("current_price") or 0),
        url=r.get("url") or "",
    )


@router.get("", response_model=PriceDropsResponse)
def get_price_drops(
    drop_percent: float = Query(5.0, ge=1, le=50, description="Min % drop"),
    limit: int = Query(20, ge=1, le=100),
    user=Depends(get_api_key_user),
):
    """Listings with significant recent price drops."""
    key_id = str(user["id"])
    check_rate_limit(key_id, user["plan"])
    record_request(key_id)

    db = get_db()
    # Get listings with price_history - need at least 2 prices and a drop
    # Simplified: get listings, then check price_history for drops
    listings = (
        db.table("listings")
        .select("id, title, brand, model, year, km, current_price, url")
        .not_.is_("current_price", "null")
        .limit(limit * 3)  # fetch more to filter
        .execute()
    )
    results: list[ListingSummary] = []
    for L in (listings.data or []):
        ph = (
            db.table("price_history")
            .select("price, timestamp")
            .eq("listing_id", L["id"])
            .order("timestamp", desc=True)
            .limit(5)
            .execute()
        )
        hist = ph.data or []
        if len(hist) >= 2:
            latest = float(hist[0]["price"])
            prev = float(hist[1]["price"])
            if prev > 0:
                pct = (prev - latest) / prev * 100
                if pct >= drop_percent:
                    L["current_price"] = latest
                    results.append(_listing_to_summary(L))
        if len(results) >= limit:
            break
    return PriceDropsResponse(listings=results, drop_percent=drop_percent)
