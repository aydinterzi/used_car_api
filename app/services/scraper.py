"""Scraper service - orchestrates scrapers and saves to DB."""

import asyncio
from datetime import datetime
from scrapers.arabam import ArabamScraper
from scrapers.sahibinden import SahibindenScraper
from scrapers.base import ListingData
from app.database import get_db


async def run_arabam(max_pages: int = 3) -> list[ListingData]:
    """Run arabam scraper."""
    scraper = ArabamScraper()
    return await scraper.scrape_listings(max_pages=max_pages)


async def run_sahibinden(max_pages: int = 2) -> list[ListingData]:
    """Run sahibinden scraper (fewer pages - Cloudflare)."""
    scraper = SahibindenScraper()
    return await scraper.scrape_listings(max_pages=max_pages)


def save_listings_to_db(listings: list[ListingData]) -> dict[str, int]:
    """Save or update listings and price history in Supabase."""
    db = get_db()
    inserted = 0
    updated = 0

    for listing in listings:
        try:
            # Check if exists
            existing = (
                db.table("listings")
                .select("id, external_id")
                .eq("external_id", listing.external_id)
                .execute()
            )

            now = datetime.utcnow().isoformat() + "Z"
            record = {
                "external_id": listing.external_id,
                "source": listing.source,
                "title": listing.title,
                "brand": listing.brand,
                "model": listing.model,
                "year": listing.year,
                "km": listing.km,
                "fuel_type": listing.fuel_type,
                "transmission": listing.transmission,
                "location": listing.location,
                "url": listing.url,
                "current_price": float(listing.price),
                "updated_at": now,
            }

            if existing.data and len(existing.data) > 0:
                listing_id = existing.data[0]["id"]
                db.table("listings").update(record).eq("id", listing_id).execute()
                # Add price to history
                db.table("price_history").insert(
                    {"listing_id": listing_id, "price": float(listing.price)}
                ).execute()
                updated += 1
            else:
                record["created_at"] = now
                ins = db.table("listings").insert(record).execute()
                if ins.data and len(ins.data) > 0:
                    listing_id = ins.data[0]["id"]
                    db.table("price_history").insert(
                        {"listing_id": listing_id, "price": float(listing.price)}
                    ).execute()
                    inserted += 1
        except Exception:
            continue

    return {"inserted": inserted, "updated": updated}
