"""
data/portfolio_store.py — Load, save, and compute P&L for portfolio positions.
Positions are persisted as portfolio.json with atomic file locking.
"""
import json
import logging
from datetime import date
from pathlib import Path
from typing import Optional

import pandas as pd
from filelock import FileLock, Timeout

from config import PORTFOLIO_FILE
from data.models import PortfolioPosition

logger = logging.getLogger(__name__)

_PORTFOLIO_PATH = Path(PORTFOLIO_FILE)
_LOCK_PATH = _PORTFOLIO_PATH.with_suffix(".json.lock")


def _ensure_file() -> None:
    if not _PORTFOLIO_PATH.exists():
        _PORTFOLIO_PATH.write_text("[]", encoding="utf-8")


def load_portfolio() -> list[PortfolioPosition]:
    """Load all positions from portfolio.json safely. Returns list of Pydantic models."""
    _ensure_file()
    lock = FileLock(_LOCK_PATH, timeout=5)
    try:
        with lock:
            raw = json.loads(_PORTFOLIO_PATH.read_text(encoding="utf-8"))
            if not isinstance(raw, list):
                return []
            return [PortfolioPosition.model_validate(p) for p in raw]
    except Exception:
        logger.error("Failed to load portfolio", exc_info=True)
        return []


def save_portfolio(positions: list[PortfolioPosition]) -> None:
    """Persist Pydantic models to portfolio.json securely via lock."""
    lock = FileLock(_LOCK_PATH, timeout=5)
    try:
        data = [p.model_dump() for p in positions]
        with lock:
            _PORTFOLIO_PATH.write_text(
                json.dumps(data, indent=2, default=str),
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
    """Add a new position to the portfolio. Returns True on success."""
    try:
        pos = PortfolioPosition(
            ticker=ticker.upper().strip(),
            shares=shares,
            purchase_date=str(purchase_date),
            cost_basis=cost_basis
        )
        positions = load_portfolio()
        positions.append(pos)
        save_portfolio(positions)
        logger.info("Added position: %s x%.2f @ $%.2f", pos.ticker, pos.shares, pos.cost_basis)
        return True
    except Exception:
        logger.error("Failed to add position: %s", ticker, exc_info=True)
        return False


def remove_position(ticker: str) -> bool:
    """Remove all positions for the given ticker. Returns True if removed."""
    positions = load_portfolio()
    original_len = len(positions)
    positions = [p for p in positions if p.ticker.upper() != ticker.upper()]
    if len(positions) == original_len:
        logger.warning("No position found for %s to remove", ticker)
        return False
    save_portfolio(positions)
    logger.info("Removed position: %s", ticker)
    return True


def get_pnl(positions: list[PortfolioPosition], live_prices: dict[str, float]) -> pd.DataFrame:
    """
    Compute unrealized P&L for all positions.
    Returns DataFrame: ticker, shares, cost_basis, current_price, total_cost, current_value, pnl, pnl_pct
    """
    rows = []
    for pos in positions:
        price = live_prices.get(pos.ticker, 0.0)
        total_cost = pos.shares * pos.cost_basis
        current_value = pos.shares * price
        pnl = current_value - total_cost
        pnl_pct = (pnl / total_cost * 100) if total_cost > 0 else 0.0
        
        rows.append({
            "ticker":         pos.ticker,
            "shares":         pos.shares,
            "cost_basis":     pos.cost_basis,
            "purchase_date":  pos.purchase_date,
            "current_price":  price,
            "total_cost":     total_cost,
            "current_value":  current_value,
            "pnl":            pnl,
            "pnl_pct":        pnl_pct,
        })
    return pd.DataFrame(rows)


def migrate_from_csv(csv_path: str = "stocks.csv") -> int:
    """One-time migration: read old stocks.csv and add entries to portfolio.json."""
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
