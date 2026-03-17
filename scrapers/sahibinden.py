"""Sahibinden.com scraper."""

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


class SahibindenScraper(BaseScraper):
    """Scraper for sahibinden.com used car listings."""

    source = "sahibinden"
    base_url = "https://www.sahibinden.com"

    async def scrape_listings(self, max_pages: int = 5) -> list[ListingData]:
        """Scrape sahibinden.com otomobil listings."""
        results: list[ListingData] = []
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            page = await context.new_page()

            # Otomobil category
            for page_num in range(1, max_pages + 1):
                url = f"{self.base_url}/ilan/otomotiv-otomobil?pagingOffset={20 * (page_num - 1)}"
                listings = await self._scrape_page(page, url)
                results.extend(listings)
                if page_num < max_pages:
                    random_delay(3, 6)  # Sağlam delay - Cloudflare
            await browser.close()
        return results

    async def _scrape_page(self, page: Page, url: str) -> list[ListingData]:
        """Scrape a single listing page."""
        results: list[ListingData] = []
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            return results

        # Sahibinden search results - class searchResultsItem
        items = await page.query_selector_all(
            "tr.searchResultsItem, .searchResultsItem, [class*='searchResults']"
        )

        for item in items:
            try:
                link = await item.query_selector("a[href*='/ilan/']")
                if not link:
                    continue
                href = await link.get_attribute("href")
                if not href or "/ilan/" not in href:
                    continue
                if not href.startswith("http"):
                    href = self.base_url + href
                external_id = extract_id_from_url(href, self.source)

                # Price - often in specific td
                price_el = await item.query_selector(
                    "[class*='searchResultsPriceValue'], .fiyat, td:nth-child(3)"
                )
                price_text = await price_el.inner_text() if price_el else ""
                price = parse_price(price_text)

                # Title
                title_el = await item.query_selector(
                    "a[href*='/ilan/'] .classifiedTitle, .searchResultsTitle, td a"
                )
                title = await title_el.inner_text() if title_el else ""
                title = (title or "").strip()

                brand, model = self._parse_title(title)
                year = parse_year(title)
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
        """Extract brand and model from title."""
        if not title:
            return None, None
        parts = title.split()
        if len(parts) >= 2:
            return parts[0], " ".join(parts[1:3]) if len(parts) > 2 else parts[1]
        return None, title
