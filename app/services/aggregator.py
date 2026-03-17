"""Aggregator service - compute avg/min/max by brand/model."""

from collections import defaultdict
from app.database import get_db


def update_aggregated_stats() -> int:
    """Recompute aggregated_stats from listings (using current_price). Returns rows updated."""
    db = get_db()
    result = (
        db.table("listings")
        .select("id, brand, model, year, current_price")
        .not_.is_("brand", "null")
        .not_.is_("current_price", "null")
        .execute()
    )
    listings = result.data or []

    agg: dict[tuple[str, str], list[tuple[int | None, float]]] = defaultdict(list)
    for L in listings:
        brand = L.get("brand") or "Unknown"
        model = L.get("model") or "Unknown"
        price = float(L["current_price"])
        year = L.get("year")
        agg[(brand, model)].append((year, price))

    updated = 0
    for (brand, model), items in agg.items():
        if not items:
            continue
        prices = [p for _, p in items]
        years = [y for y, _ in items if y is not None]
        row = {
            "brand": brand,
            "model": model,
            "year_min": min(years) if years else None,
            "year_max": max(years) if years else None,
            "avg_price": sum(prices) / len(prices),
            "min_price": min(prices),
            "max_price": max(prices),
            "sample_count": len(prices),
        }
        db.table("aggregated_stats").upsert(
            row,
            on_conflict="brand,model",
        ).execute()
        updated += 1
    return updated
