"""Arabam.com scraper."""

import re
from playwright.async_api import async_playwright, Page
from scrapers.base import (
    BaseScraper,
    ListingData,
    extract_id_from_url,
    parse_price,
    parse_km,
    parse_year,
    random_delay,
)


class ArabamScraper(BaseScraper):
    """Scraper for arabam.com used car listings."""

    source = "arabam"
    base_url = "https://www.arabam.com"

    async def scrape_listings(self, max_pages: int = 5) -> list[ListingData]:
        """Scrape arabam.com otomobil listings."""
        results: list[ListingData] = []
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            page = await context.new_page()

            for page_num in range(1, max_pages + 1):
                url = f"{self.base_url}/ikinci-el/otomobil?page={page_num}"
                listings = await self._scrape_page(page, url)
                results.extend(listings)
                if page_num < max_pages:
                    random_delay(2, 4)
            await browser.close()
        return results

    async def _scrape_page(self, page: Page, url: str) -> list[ListingData]:
        """Scrape a single listing page."""
        results: list[ListingData] = []
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_load_state("networkidle", timeout=10000)
        except Exception:
            return results

        # Arabam uses various structures - try common selectors
        # Listing cards often in [data-testid] or class-based
        items = await page.query_selector_all(
            "a[href*='/ilan/'], [data-testid*='listing'], .listing-card, .searchResultsItem"
        )

        for item in items:
            try:
                href = await item.get_attribute("href")
                if not href or "/ilan/" not in href:
                    continue
                if not href.startswith("http"):
                    href = self.base_url + href
                external_id = extract_id_from_url(href, self.source)

                # Try to get price
                price_el = await item.query_selector(
                    "[class*='price'], [class*='fiyat'], [data-testid*='price']"
                )
                price_text = await price_el.inner_text() if price_el else ""
                price = parse_price(price_text)

                # Title - often in h2 or similar
                title_el = await item.query_selector("h2, h3, [class*='title'], [class*='baslik']")
                title = await title_el.inner_text() if title_el else ""
                title = (title or "").strip()

                # Extract brand/model from title (e.g. "BMW 320i 2020")
                brand, model = self._parse_title(title)

                # Year from title
                year = parse_year(title)

                # Km - look for km pattern
                text = await item.inner_text()
                km = parse_km(text)

                if price and href:
                    results.append(
                        ListingData(
                            external_id=external_id,
                            source=self.source,
                            title=title or "Unknown",
                            brand=brand or "Unknown",
                            model=model or "Unknown",
                            year=year,
                            km=km,
                            fuel_type=None,
                            transmission=None,
                            location=None,
                            url=href,
                            price=price,
                        )
                    )
            except Exception:
                continue
        return results

    def _parse_title(self, title: str) -> tuple[str | None, str | None]:
        """Extract brand and model from title. Simple heuristic."""
        if not title:
            return None, None
        parts = title.split()
        if len(parts) >= 2:
            return parts[0], " ".join(parts[1:3]) if len(parts) > 2 else parts[1]
        return None, title
