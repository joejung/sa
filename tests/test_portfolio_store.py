import json
from pathlib import Path
from datetime import date
import pytest
from filelock import FileLock

from data.models import PortfolioPosition
import data.portfolio_store as store

@pytest.fixture
def temp_portfolio_file(tmp_path, monkeypatch):
    """Fixture to use a temporary file for portfolio tests."""
    test_file = tmp_path / "test_portfolio.json"
    test_file.write_text("[]", encoding="utf-8")
    
    # Monkeypatch the module constants
    monkeypatch.setattr(store, "_PORTFOLIO_PATH", test_file)
    monkeypatch.setattr(store, "_LOCK_PATH", test_file.with_suffix(".json.lock"))
    return test_file

def test_load_empty_portfolio(temp_portfolio_file):
    positions = store.load_portfolio()
    assert len(positions) == 0

def test_add_position(temp_portfolio_file):
    success = store.add_position("AAPL", 10.0, date(2023, 1, 1), 150.0)
    assert success is True
    
    positions = store.load_portfolio()
    assert len(positions) == 1
    assert positions[0].ticker == "AAPL"
    assert positions[0].shares == 10.0
    assert positions[0].cost_basis == 150.0

def test_add_multiple_and_remove(temp_portfolio_file):
    store.add_position("AAPL", 5.0, date(2023, 1, 1), 150.0)
    store.add_position("MSFT", 10.0, date(2023, 2, 1), 250.0)
    
    positions = store.load_portfolio()
    assert len(positions) == 2
    
    # Remove AAPL
    success = store.remove_position("AAPL")
    assert success is True
    
    positions_after = store.load_portfolio()
    assert len(positions_after) == 1
    assert positions_after[0].ticker == "MSFT"

def test_remove_nonexistent(temp_portfolio_file):
    success = store.remove_position("TSLA")
    assert success is False

def test_get_pnl():
    positions = [
        PortfolioPosition(ticker="AAPL", shares=10.0, purchase_date="2023-01-01", cost_basis=100.0),
        PortfolioPosition(ticker="MSFT", shares=5.0, purchase_date="2023-01-01", cost_basis=200.0),
    ]
    live_prices = {
        "AAPL": 150.0,  # $50 profit per share * 10 = $500 total PnL
        "MSFT": 180.0,  # $20 loss per share * 5 = -$100 total PnL
    }
    
    df = store.get_pnl(positions, live_prices)
    assert len(df) == 2
    
    aapl_row = df[df["ticker"] == "AAPL"].iloc[0]
    assert aapl_row["pnl"] == 500.0
    assert aapl_row["pnl_pct"] == 50.0  # (500 / 1000) * 100
    
    msft_row = df[df["ticker"] == "MSFT"].iloc[0]
    assert msft_row["pnl"] == -100.0
    assert msft_row["pnl_pct"] == -10.0  # (-100 / 1000) * 100
