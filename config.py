"""
config.py — Global constants and configuration for the sahelper dashboard.
"""
import os
import logging
from dotenv import load_dotenv

load_dotenv()

# ── App Identity ─────────────────────────────────────────────────────────────
APP_NAME = "SAHelper Pro"
APP_ICON = "📈"
APP_VERSION = "1.0.0"

# ── Data / Cache ─────────────────────────────────────────────────────────────
CACHE_TTL_SECONDS = 300          # 5 minutes for market data
PORTFOLIO_FILE = "portfolio.json"
WATCHLIST_FILE = "watchlist.json"

# ── Default Watchlist ─────────────────────────────────────────────────────────
DEFAULT_WATCHLIST = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "SPY"]

# ── Chart Periods ─────────────────────────────────────────────────────────────
CHART_PERIODS = {
    "1W":  ("7d",  "1d"),
    "1M":  ("1mo", "1d"),
    "3M":  ("3mo", "1d"),
    "6M":  ("6mo", "1d"),
    "1Y":  ("1y",  "1wk"),
    "5Y":  ("5y",  "1wk"),
}

# ── Color Palette ─────────────────────────────────────────────────────────────
COLOR = {
    "primary":    "#00C4FF",
    "positive":   "#00D084",
    "negative":   "#FF4D6A",
    "neutral":    "#8A8FA8",
    "bg_card":    "#1A1D2E",
    "bg_sidebar": "#13152B",
    "text_main":  "#EAEAF0",
    "text_muted": "#6B7280",
    "border":     "#2A2D42",
}

# ── Seeking Alpha Credentials ─────────────────────────────────────────────────
SA_EMAIL = os.getenv("SA_EMAIL", "")
SA_PASSWORD = os.getenv("SA_PASSWORD", "")

# ── Logging Setup (called once at app startup) ────────────────────────────────
def setup_logging() -> None:
    """Configure structured logging for the entire application."""
    os.makedirs("logs", exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler("logs/sahelper.log", encoding="utf-8"),
        ],
    )
