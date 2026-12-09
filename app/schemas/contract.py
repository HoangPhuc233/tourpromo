"""Hợp đồng với TourHub. Phải khớp app/schemas/pricing.py bên tour-api."""

from datetime import date

from pydantic import BaseModel, Field


class QuoteRequest(BaseModel):
    user_id: int
    tour_id: int
    departure_id: int
    travelers: int = Field(ge=1, le=50)
    subtotal_vnd: int = Field(ge=0)
    promo_code: str | None = Field(default=None, min_length=1, max_length=32)
    departure_date: date | None = None


class PromoQuote(BaseModel):
    valid: bool
    discount_vnd: int = Field(default=0, ge=0)
    reason: str | None = None
    campaign_name: str | None = None


class RedeemRequest(BaseModel):
    booking_id: int
    user_id: int
    tour_id: int
    travelers: int = Field(ge=1, le=50)
    subtotal_vnd: int = Field(ge=0)
    promo_code: str | None = None
    departure_date: date | None = None
    idempotency_key: str = Field(min_length=8, max_length=64)


class RedeemResult(BaseModel):
    redemption_id: str
    discount_vnd: int = Field(ge=0)
