"""Undervalued listings endpoint."""

from fastapi import APIRouter, Depends, Query
from app.database import get_db
from app.schemas.responses import UndervaluedResponse, ListingSummary
from app.middleware.api_key_auth import get_api_key_user
from app.middleware.rate_limiter import check_rate_limit, record_request

router = APIRouter(prefix="/undervalued", tags=["undervalued"])


@router.get("", response_model=UndervaluedResponse)
def get_undervalued(
    brand: str | None = Query(None),
    model: str | None = Query(None),
    threshold: float = Query(0.85, ge=0.5, le=1.0),
    limit: int = Query(20, ge=1, le=100),
    user=Depends(get_api_key_user),
):
    """Listings priced below avg * threshold (default 85%)."""
    key_id = str(user["id"])
    check_rate_limit(key_id, user["plan"])
    record_request(key_id)

    db = get_db()
    # Get aggregated stats to know avg per brand/model
    stats = db.table("aggregated_stats").select("brand, model, avg_price").execute()
    avg_by_bm = {
        (r["brand"], r["model"]): float(r["avg_price"])
        for r in (stats.data or [])
    }

    query = (
        db.table("listings")
        .select("id, title, brand, model, year, km, current_price, url")
        .not_.is_("current_price", "null")
    )
    if brand:
        query = query.eq("brand", brand)
    if model:
        query = query.eq("model", model)
    listings = query.limit(limit * 5).execute()

    results: list[ListingSummary] = []
    for L in (listings.data or []):
        bm = (L["brand"], L["model"])
        avg = avg_by_bm.get(bm)
        if not avg or avg <= 0:
            continue
        price = float(L["current_price"])
        if price < avg * threshold:
            results.append(
                ListingSummary(
                    id=str(L["id"]),
                    title=L.get("title") or "",
                    brand=L.get("brand") or "",
                    model=L.get("model") or "",
                    year=L.get("year"),
                    km=L.get("km"),
                    price=price,
                    url=L.get("url") or "",
                )
            )
        if len(results) >= limit:
            break
    avg_price = 0
    if brand and model and (brand, model) in avg_by_bm:
        avg_price = avg_by_bm[(brand, model)]
    return UndervaluedResponse(listings=results, avg_price=avg_price)
