from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class RealEstateSearchCriteria(BaseModel):
    city: str | None = None
    max_price: float | None = None
    min_surface_m2: float | None = None
    min_rooms: int | None = None
    property_type: str | None = None
    keywords: list[str] = Field(default_factory=list)


class RealEstateListing(BaseModel):
    source: str
    title: str
    url: str
    address: str | None = None
    city: str | None = None
    price: float | None = None
    surface_m2: float | None = None
    rooms: int | None = None
    contact_name: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None
    description: str | None = None
    raw_data: dict[str, Any] = Field(default_factory=dict)


class ListingScore(BaseModel):
    listing_url: str
    score: float
    strengths: list[str]
    weaknesses: list[str]
    recommendation: str


class RealEstateReport(BaseModel):
    generated_at: datetime
    criteria: RealEstateSearchCriteria
    listings: list[RealEstateListing]
    scores: list[ListingScore]
    summary: str
    markdown_report: str
