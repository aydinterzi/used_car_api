"""Trending listings endpoint."""

from fastapi import APIRouter, Depends, Query
from app.database import get_db
from app.schemas.responses import TrendingResponse, ListingSummary
from app.middleware.api_key_auth import get_api_key_user
from app.middleware.rate_limiter import check_rate_limit, record_request

router = APIRouter(prefix="/trending", tags=["trending"])


@router.get("", response_model=TrendingResponse)
def get_trending(
    limit: int = Query(20, ge=1, le=100),
    user=Depends(get_api_key_user),
):
    """Listings with most price changes (trending)."""
    key_id = str(user["id"])
    check_rate_limit(key_id, user["plan"])
    record_request(key_id)

    db = get_db()
    # Count price_history per listing, order by count desc
    ph = db.table("price_history").select("listing_id").execute()
    counts: dict[str, int] = {}
    for r in (ph.data or []):
        lid = r["listing_id"]
        counts[lid] = counts.get(lid, 0) + 1

    sorted_ids = sorted(counts.keys(), key=lambda x: counts[x], reverse=True)[:limit]
    if not sorted_ids:
        # Fallback: recent listings
        listings = (
            db.table("listings")
            .select("id, title, brand, model, year, km, current_price, url")
            .not_.is_("current_price", "null")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        data = listings.data or []
    else:
        results: list[dict] = []
        for lid in sorted_ids:
            r = (
                db.table("listings")
                .select("id, title, brand, model, year, km, current_price, url")
                .eq("id", lid)
                .execute()
            )
            if r.data:
                results.append(r.data[0])
        data = results

    listings_out = [
        ListingSummary(
            id=str(r["id"]),
            title=r.get("title") or "",
            brand=r.get("brand") or "",
            model=r.get("model") or "",
            year=r.get("year"),
            km=r.get("km"),
            price=float(r.get("current_price") or 0),
            url=r.get("url") or "",
        )
        for r in data
    ]
    return TrendingResponse(listings=listings_out)
