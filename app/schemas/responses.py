"""Response schemas for API."""

from pydantic import BaseModel
from datetime import datetime


class PriceHistoryItem(BaseModel):
    price: float
    timestamp: datetime


class PriceHistoryResponse(BaseModel):
    listing_id: str
    history: list[PriceHistoryItem]


class AveragePriceResponse(BaseModel):
    brand: str
    model: str
    avg_price: float
    min_price: float
    max_price: float
    sample_count: int


class ListingSummary(BaseModel):
    id: str
    title: str
    brand: str
    model: str
    year: int | None
    km: int | None
    price: float
    url: str


class PriceDropsResponse(BaseModel):
    listings: list[ListingSummary]
    drop_percent: float


class UndervaluedResponse(BaseModel):
    listings: list[ListingSummary]
    avg_price: float


class TrendingResponse(BaseModel):
    listings: list[ListingSummary]


class UsageResponse(BaseModel):
    plan: str
    used_today: int
    used_month: int
    limit_today: int | None
    limit_month: int | None
    remaining_today: int | None
    remaining_month: int | None


class RegisterResponse(BaseModel):
    api_key: str
    plan: str
    message: str
