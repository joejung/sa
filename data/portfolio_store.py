"""
data/portfolio_store.py — Load, save, and compute P&L for portfolio positions.
Positions are persisted as portfolio.json.
"""
import json
import logging
from datetime import date
from pathlib import Path
from typing import Optional

import pandas as pd

from config import PORTFOLIO_FILE

logger = logging.getLogger(__name__)

_PORTFOLIO_PATH = Path(PORTFOLIO_FILE)


def _ensure_file() -> None:
    if not _PORTFOLIO_PATH.exists():
        _PORTFOLIO_PATH.write_text("[]", encoding="utf-8")


def load_portfolio() -> list[dict]:
    """Load all positions from portfolio.json. Returns list of position dicts."""
    _ensure_file()
    try:
        raw = json.loads(_PORTFOLIO_PATH.read_text(encoding="utf-8"))
        return raw if isinstance(raw, list) else []
    except Exception:
        logger.error("Failed to load portfolio", exc_info=True)
        return []


def save_portfolio(positions: list[dict]) -> None:
    """Persist positions list to portfolio.json."""
    try:
        _PORTFOLIO_PATH.write_text(
            json.dumps(positions, indent=2, default=str),
            encoding="utf-8"
        )
        logger.info("Portfolio saved: %d positions", len(positions))
    except Exception:
        logger.error("Failed to save portfolio", exc_info=True)


def add_position(
    ticker: str,
    shares: float,
    purchase_date: date,
    cost_basis: float,
) -> bool:
    """
    Add a new position to the portfolio.
    Returns True on success, False on error.
    """
    positions = load_portfolio()
    positions.append({
        "ticker":        ticker.upper().strip(),
        "shares":        shares,
        "purchase_date": str(purchase_date),
        "cost_basis":    cost_basis,
    })
    save_portfolio(positions)
    logger.info("Added position: %s x%.2f @ $%.2f", ticker, shares, cost_basis)
    return True


def remove_position(ticker: str) -> bool:
    """Remove all positions for the given ticker. Returns True if removed."""
    positions = load_portfolio()
    original_len = len(positions)
    positions = [p for p in positions if p.get("ticker", "").upper() != ticker.upper()]
    if len(positions) == original_len:
        logger.warning("No position found for %s to remove", ticker)
        return False
    save_portfolio(positions)
    logger.info("Removed position: %s", ticker)
    return True


def get_pnl(positions: list[dict], live_prices: dict[str, float]) -> pd.DataFrame:
    """
    Compute unrealized P&L for all positions.

    Args:
        positions: list of position dicts from load_portfolio()
        live_prices: dict mapping ticker → current price

    Returns:
        DataFrame with columns: ticker, shares, cost_basis, current_price,
                                  total_cost, current_value, pnl, pnl_pct
    """
    rows = []
    for pos in positions:
        ticker = pos.get("ticker", "")
        shares = float(pos.get("shares", 0))
        cost = float(pos.get("cost_basis", 0))
        price = live_prices.get(ticker, 0.0)
        total_cost = shares * cost
        current_value = shares * price
        pnl = current_value - total_cost
        pnl_pct = (pnl / total_cost * 100) if total_cost > 0 else 0.0
        rows.append({
            "ticker":         ticker,
            "shares":         shares,
            "cost_basis":     cost,
            "purchase_date":  pos.get("purchase_date", ""),
            "current_price":  price,
            "total_cost":     total_cost,
            "current_value":  current_value,
            "pnl":            pnl,
            "pnl_pct":        pnl_pct,
        })
    return pd.DataFrame(rows)


def migrate_from_csv(csv_path: str = "stocks.csv") -> int:
    """
    One-time migration: read old stocks.csv and add entries to portfolio.json.
    Returns number of rows migrated.
    """
    csv_file = Path(csv_path)
    if not csv_file.exists():
        return 0
    try:
        df = pd.read_csv(csv_file, header=None, names=["ticker", "quantity", "purchase_date"])
        count = 0
        for _, row in df.iterrows():
            add_position(
                ticker=str(row["ticker"]),
                shares=float(row["quantity"]),
                purchase_date=row["purchase_date"],
                cost_basis=0.0,
            )
            count += 1
        logger.info("Migrated %d rows from %s", count, csv_path)
        return count
    except Exception:
        logger.error("CSV migration failed", exc_info=True)
        return 0
