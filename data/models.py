"""
data/models.py — Pydantic models for type safety and validation across the app.
"""
from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PortfolioPosition(BaseModel):
    """Represents a single stock position held by the user."""
    ticker: str = Field(..., description="Stock ticker symbol")
    shares: float = Field(..., ge=0, description="Number of shares held")
    purchase_date: str = Field(..., description="Date of purchase (YYYY-MM-DD)")
    cost_basis: float = Field(..., ge=0, description="Cost basis per share")

    model_config = ConfigDict(from_attributes=True)


class WatchlistEntry(BaseModel):
    """Represents a ticker in the user's watchlist."""
    ticker: str = Field(..., description="Stock ticker symbol")

    model_config = ConfigDict(from_attributes=True)


class QuoteData(BaseModel):
    """Flat quote data returned by market_data.get_quote()"""
    ticker: str
    name: str
    price: float
    prev_close: float
    change: float
    change_pct: float
    market_cap: Optional[float] = None
    volume: Optional[int] = None
    day_high: Optional[float] = None
    day_low: Optional[float] = None
    week52_high: Optional[float] = None
    week52_low: Optional[float] = None
    pe_ratio: Optional[float] = None
    eps: Optional[float] = None
    dividend_yield: Optional[float] = None
    beta: Optional[float] = None
    sector: str = "N/A"
    industry: str = "N/A"
    description: str = ""
    website: str = ""
