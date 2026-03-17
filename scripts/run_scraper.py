#!/usr/bin/env python3
"""Run scrapers and save to database. Use: python scripts/run_scraper.py"""

import asyncio
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

load_dotenv()

from app.services.scraper import run_arabam, run_sahibinden, save_listings_to_db
from app.services.aggregator import update_aggregated_stats


async def main():
    """Run arabam (primary) and optionally sahibinden."""
    print("Starting scrapers...")
    arabam_listings = await run_arabam(max_pages=3)
    print(f"Arabam: {len(arabam_listings)} listings")
    sahibinden_listings = await run_sahibinden(max_pages=2)
    print(f"Sahibinden: {len(sahibinden_listings)} listings")

    all_listings = arabam_listings + sahibinden_listings
    if not all_listings:
        print("No listings scraped. Check selectors or site structure.")
        return

    if os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_SERVICE_KEY"):
        stats = save_listings_to_db(all_listings)
        print(f"DB: inserted={stats['inserted']}, updated={stats['updated']}")
        updated = update_aggregated_stats()
        print(f"Aggregator: {updated} brand/model stats updated")
    else:
        print("Set SUPABASE_URL and SUPABASE_SERVICE_KEY to save to DB.")


if __name__ == "__main__":
    asyncio.run(main())
