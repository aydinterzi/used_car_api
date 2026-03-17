"""Average price endpoint."""

from fastapi import APIRouter, Depends, Query
from app.database import get_db
from app.schemas.responses import AveragePriceResponse
from app.middleware.api_key_auth import get_api_key_user
from app.middleware.rate_limiter import check_rate_limit, record_request

router = APIRouter(prefix="/average-price", tags=["average-price"])


@router.get("", response_model=AveragePriceResponse)
def get_average_price(
    brand: str = Query(..., description="Car brand (e.g. BMW)"),
    model: str = Query(..., description="Car model (e.g. 320i)"),
    user=Depends(get_api_key_user),
):
    """Get average, min, max price for a brand/model."""
    key_id = str(user["id"])
    check_rate_limit(key_id, user["plan"])
    record_request(key_id)

    db = get_db()
    result = (
        db.table("aggregated_stats")
        .select("brand, model, avg_price, min_price, max_price, sample_count")
        .eq("brand", brand)
        .eq("model", model)
        .execute()
    )
    if not result.data:
        return AveragePriceResponse(
            brand=brand,
            model=model,
            avg_price=0,
            min_price=0,
            max_price=0,
            sample_count=0,
        )
    r = result.data[0]
    return AveragePriceResponse(
        brand=r["brand"],
        model=r["model"],
        avg_price=float(r["avg_price"]),
        min_price=float(r["min_price"]),
        max_price=float(r["max_price"]),
        sample_count=r["sample_count"],
    )
