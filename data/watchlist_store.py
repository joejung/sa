"""
data/watchlist_store.py — Persist and load the user's watchlist.
"""
import json
import logging
from pathlib import Path

from config import WATCHLIST_FILE, DEFAULT_WATCHLIST

logger = logging.getLogger(__name__)
_WATCHLIST_PATH = Path(WATCHLIST_FILE)


def load_watchlist() -> list[str]:
    """Return list of ticker strings from watchlist.json."""
    if not _WATCHLIST_PATH.exists():
        save_watchlist(DEFAULT_WATCHLIST)
        return list(DEFAULT_WATCHLIST)
    try:
        data = json.loads(_WATCHLIST_PATH.read_text(encoding="utf-8"))
        return [t.upper() for t in data if isinstance(t, str)]
    except Exception:
        logger.error("Failed to load watchlist", exc_info=True)
        return list(DEFAULT_WATCHLIST)


def save_watchlist(tickers: list[str]) -> None:
    """Persist watchlist tickers to watchlist.json."""
    try:
        _WATCHLIST_PATH.write_text(
            json.dumps([t.upper() for t in tickers], indent=2),
            encoding="utf-8"
        )
    except Exception:
        logger.error("Failed to save watchlist", exc_info=True)


def add_to_watchlist(ticker: str) -> bool:
    """Add a ticker if not already present. Returns True if added."""
    wl = load_watchlist()
    t = ticker.upper().strip()
    if t in wl:
        return False
    wl.append(t)
    save_watchlist(wl)
    logger.info("Added %s to watchlist", t)
    return True


def remove_from_watchlist(ticker: str) -> bool:
    """Remove a ticker. Returns True if removed."""
    wl = load_watchlist()
    t = ticker.upper().strip()
    if t not in wl:
        return False
    wl.remove(t)
    save_watchlist(wl)
    logger.info("Removed %s from watchlist", t)
    return True
