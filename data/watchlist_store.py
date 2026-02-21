"""
data/watchlist_store.py — Persist and load the user's watchlist safely.
"""
import json
import logging
from pathlib import Path

from filelock import FileLock

from config import WATCHLIST_FILE, DEFAULT_WATCHLIST
from data.models import WatchlistEntry

logger = logging.getLogger(__name__)

_WATCHLIST_PATH = Path(WATCHLIST_FILE)
_LOCK_PATH = _WATCHLIST_PATH.with_suffix(".json.lock")


def _ensure_file() -> None:
    if not _WATCHLIST_PATH.exists():
        default_data = [{"ticker": t} for t in DEFAULT_WATCHLIST]
        _WATCHLIST_PATH.write_text(json.dumps(default_data, indent=2), encoding="utf-8")


def load_watchlist() -> list[WatchlistEntry]:
    """Load watchlist tickers safely. Returns list of Pydantic models."""
    _ensure_file()
    lock = FileLock(_LOCK_PATH, timeout=5)
    try:
        with lock:
            raw = json.loads(_WATCHLIST_PATH.read_text(encoding="utf-8"))
            if not isinstance(raw, list):
                return []
            
            # Migrate old string-only format to dict format if necessary
            migrated = []
            for item in raw:
                if isinstance(item, str):
                    migrated.append({"ticker": item})
                elif isinstance(item, dict):
                    migrated.append(item)
                    
            return [WatchlistEntry.model_validate(item) for item in migrated]
    except Exception:
        logger.error("Failed to load watchlist", exc_info=True)
        return []


def save_watchlist(entries: list[WatchlistEntry]) -> None:
    """Persist Pydantic models to watchlist.json securely via lock."""
    lock = FileLock(_LOCK_PATH, timeout=5)
    try:
        data = [e.model_dump() for e in entries]
        with lock:
            _WATCHLIST_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
        logger.debug("Watchlist saved: %d tickers", len(entries))
    except Exception:
        logger.error("Failed to save watchlist", exc_info=True)


def get_watchlist_tickers() -> list[str]:
    """Helper method directly returning the list of ticker strings."""
    entries = load_watchlist()
    return [e.ticker for e in entries]


def add_to_watchlist(ticker: str) -> bool:
    """Add a ticker to the watchlist if it's not already there."""
    ticker = ticker.upper().strip()
    if not ticker:
        return False
    
    entries = load_watchlist()
    if any(e.ticker == ticker for e in entries):
        logger.info("%s already in watchlist", ticker)
        return True
    
    entries.append(WatchlistEntry(ticker=ticker))
    save_watchlist(entries)
    logger.info("Added %s to watchlist", ticker)
    return True


def remove_from_watchlist(ticker: str) -> bool:
    """Remove a ticker from the watchlist."""
    ticker = ticker.upper()
    entries = load_watchlist()
    
    original_len = len(entries)
    entries = [e for e in entries if e.ticker != ticker]
    if len(entries) == original_len:
        logger.warning("Ticker %s not found in watchlist to remove", ticker)
        return False
    
    save_watchlist(entries)
    logger.info("Removed %s from watchlist", ticker)
    return True
