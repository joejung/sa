import pytest
from pydantic import ValidationError
from data.models import PortfolioPosition, WatchlistEntry

def test_portfolio_position_valid():
    pos = PortfolioPosition(
        ticker="AAPL",
        shares=10.5,
        purchase_date="2023-01-01",
        cost_basis=150.0
    )
    assert pos.ticker == "AAPL"
    assert pos.shares == 10.5
    assert pos.cost_basis == 150.0

def test_portfolio_position_invalid_shares():
    with pytest.raises(ValidationError):
        PortfolioPosition(
            ticker="AAPL",
            shares=-5,  # Invalid: negative shares
            purchase_date="2023-01-01",
            cost_basis=150.0
        )

def test_portfolio_position_invalid_cost_basis():
    with pytest.raises(ValidationError):
        PortfolioPosition(
            ticker="AAPL",
            shares=10,
            purchase_date="2023-01-01",
            cost_basis=-10.0  # Invalid: negative cost
        )

def test_watchlist_entry():
    entry = WatchlistEntry(ticker="msft")
    assert entry.ticker == "msft"
