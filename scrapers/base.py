"""Base scraper interface and common utilities."""

import re
import hashlib
import time
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class ListingData:
    """Unified listing data from any source."""

    external_id: str
    source: str
    title: str
    brand: str
    model: str
    year: int | None
    km: int | None
    fuel_type: str | None
    transmission: str | None
    location: str | None
    url: str
    price: float


def extract_id_from_url(url: str, source: str) -> str:
    """Extract listing ID from URL for external_id."""
    # arabam: /ilan/123456
    # sahibinden: /ilan/123456
    match = re.search(r"/ilan[/-]?(\d+)", url)
    if match:
        return f"{source}_{match.group(1)}"
    # Fallback: hash the URL
    return f"{source}_{hashlib.md5(url.encode()).hexdigest()[:12]}"


def parse_price(text: str) -> float | None:
    """Parse price from text like '1.250.000 TL' or '1250000'."""
    if not text:
        return None
    # Remove non-numeric except dot
    cleaned = re.sub(r"[^\d.]", "", str(text).strip())
    if not cleaned:
        return None
    try:
        return float(cleaned.replace(".", ""))
    except ValueError:
        return None


def parse_km(text: str) -> int | None:
    """Parse km from text like '150.000 km'."""
    if not text:
        return None
    cleaned = re.sub(r"[^\d]", "", str(text).strip())
    if not cleaned:
        return None
    try:
        return int(cleaned)
    except ValueError:
        return None


def parse_year(text: str) -> int | None:
    """Parse year from text."""
    if not text:
        return None
    match = re.search(r"\b(19|20)\d{2}\b", str(text))
    if match:
        return int(match.group(0))
    return None


def random_delay(min_sec: float = 2, max_sec: float = 5) -> None:
    """Random delay to avoid rate limiting."""
    time.sleep(random.uniform(min_sec, max_sec))


class BaseScraper(ABC):
    """Abstract base for scrapers."""

    source: str = ""

    @abstractmethod
    async def scrape_listings(self, max_pages: int = 5) -> list[ListingData]:
        """Scrape listings and return unified data."""
        pass
