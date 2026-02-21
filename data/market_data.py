"""
data/market_data.py — Market data from Yahoo Finance via yfinance.
Cached with Streamlit's cache_data for performance.
"""
import logging
from typing import Optional
import yfinance as yf
import pandas as pd
import streamlit as st

from config import CACHE_TTL_SECONDS

logger = logging.getLogger(__name__)


@st.cache_data(ttl=CACHE_TTL_SECONDS)
def get_quote(ticker: str) -> dict:
    """
    Fetch current quote data for a single ticker.
    Returns a flat dict with the most useful fields, or empty dict on error.
    """
    try:
        t = yf.Ticker(ticker)
        info = t.fast_info
        full_info = t.info  # may be slow; cached by streamlit
        return {
            "ticker":         ticker.upper(),
            "name":           full_info.get("longName", ticker),
            "price":          info.last_price,
            "prev_close":     info.previous_close,
            "change":         info.last_price - info.previous_close,
            "change_pct":     (info.last_price - info.previous_close) / info.previous_close * 100,
            "market_cap":     info.market_cap,
            "volume":         info.three_month_average_volume,
            "day_high":       info.day_high,
            "day_low":        info.day_low,
            "week52_high":    info.fifty_two_week_high,
            "week52_low":     info.fifty_two_week_low,
            "pe_ratio":       full_info.get("trailingPE"),
            "eps":            full_info.get("trailingEps"),
            "dividend_yield": full_info.get("dividendYield"),
            "beta":           full_info.get("beta"),
            "sector":         full_info.get("sector", "N/A"),
            "industry":       full_info.get("industry", "N/A"),
            "description":    full_info.get("longBusinessSummary", ""),
            "website":        full_info.get("website", ""),
        }
    except Exception:
        logger.error("Failed to fetch quote for %s", ticker, exc_info=True)
        return {}


@st.cache_data(ttl=CACHE_TTL_SECONDS)
def get_history(ticker: str, period: str = "1mo", interval: str = "1d") -> pd.DataFrame:
    """
    Fetch OHLCV history for a ticker.
    Returns DataFrame with columns: Open, High, Low, Close, Volume.
    """
    try:
        df = yf.download(ticker, period=period, interval=interval,
                         progress=False, auto_adjust=True)
        if df.empty:
            logger.warning("Empty history returned for %s", ticker)
        return df
    except Exception:
        logger.error("Failed to fetch history for %s", ticker, exc_info=True)
        return pd.DataFrame()


@st.cache_data(ttl=CACHE_TTL_SECONDS)
def get_financials(ticker: str) -> dict:
    """
    Fetch quarterly financials: income statement, balance sheet, cash flow.
    Returns dict of DataFrames.
    """
    try:
        t = yf.Ticker(ticker)
        return {
            "income":      t.quarterly_income_stmt,
            "balance":     t.quarterly_balance_sheet,
            "cashflow":    t.quarterly_cashflow,
        }
    except Exception:
        logger.error("Failed to fetch financials for %s", ticker, exc_info=True)
        return {}


@st.cache_data(ttl=CACHE_TTL_SECONDS)
def get_news(ticker: str) -> list[dict]:
    """
    Fetch recent news for a ticker.
    Returns list of dicts: title, publisher, link, providerPublishTime.
    """
    try:
        t = yf.Ticker(ticker)
        raw = t.news or []
        return [
            {
                "title":     item.get("content", {}).get("title", ""),
                "publisher": item.get("content", {}).get("provider", {}).get("displayName", ""),
                "link":      item.get("content", {}).get("canonicalUrl", {}).get("url", ""),
                "published": item.get("content", {}).get("pubDate", ""),
            }
            for item in raw[:10]
        ]
    except Exception:
        logger.error("Failed to fetch news for %s", ticker, exc_info=True)
        return []


@st.cache_data(ttl=CACHE_TTL_SECONDS)
def get_bulk_quotes(tickers: list[str]) -> pd.DataFrame:
    """
    Fetch current price and daily change for a list of tickers efficiently.
    Returns a DataFrame indexed by ticker.
    """
    if not tickers:
        return pd.DataFrame()
    try:
        data = yf.download(
            tickers, period="2d", interval="1d",
            progress=False, auto_adjust=True, group_by="ticker"
        )
        rows = []
        for ticker in tickers:
            try:
                if len(tickers) == 1:
                    closes = data["Close"]
                else:
                    closes = data[ticker]["Close"]
                closes = closes.dropna()
                if len(closes) < 2:
                    continue
                prev, last = float(closes.iloc[-2]), float(closes.iloc[-1])
                rows.append({
                    "ticker":     ticker,
                    "price":      last,
                    "prev_close": prev,
                    "change":     last - prev,
                    "change_pct": (last - prev) / prev * 100,
                })
            except Exception:
                logger.warning("Skipping %s in bulk quote", ticker)
        return pd.DataFrame(rows).set_index("ticker") if rows else pd.DataFrame()
    except Exception:
        logger.error("Bulk quote fetch failed", exc_info=True)
        return pd.DataFrame()


def fmt_market_cap(value: Optional[float]) -> str:
    """Format a raw market cap number into human-readable string."""
    if value is None:
        return "N/A"
    if value >= 1e12:
        return f"${value/1e12:.2f}T"
    if value >= 1e9:
        return f"${value/1e9:.2f}B"
    if value >= 1e6:
        return f"${value/1e6:.2f}M"
    return f"${value:,.0f}"
