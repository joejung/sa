"""
pages/3_Watchlist.py — Live quote watchlist with sparklines.
"""
import logging
import streamlit as st
import pandas as pd

from config import COLOR
from data.watchlist_store import load_watchlist, add_to_watchlist, remove_from_watchlist
from data.market_data import get_bulk_quotes, get_history
from components.price_chart import build_mini_sparkline

logger = logging.getLogger(__name__)

st.set_page_config(page_title="Watchlist · SAHelper Pro", page_icon="👁", layout="wide")

st.markdown('<h2 style="color:#EAEAF0;margin-bottom:4px;">👁 Watchlist</h2>', unsafe_allow_html=True)
st.markdown(f'<p style="color:{COLOR["text_muted"]};margin-bottom:20px;">Track live quotes for your favorite tickers.</p>', unsafe_allow_html=True)

# ── Sidebar controls ───────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ➕ Add Ticker")
    new_ticker = st.text_input("Symbol", placeholder="e.g. NVDA").upper().strip()
    if st.button("Add to Watchlist", use_container_width=True):
        if new_ticker:
            added = add_to_watchlist(new_ticker)
            if added:
                st.success(f"{new_ticker} added")
            else:
                st.warning(f"{new_ticker} already in watchlist")
        else:
            st.warning("Enter a ticker symbol")

# ── Load watchlist ─────────────────────────────────────────────────────────────
watchlist = load_watchlist()

if not watchlist:
    st.info("Your watchlist is empty. Add tickers using the sidebar.")
    st.stop()

# ── Bulk quote fetch ───────────────────────────────────────────────────────────
with st.spinner("Fetching live quotes…"):
    quotes = get_bulk_quotes(watchlist)

# ── Render table ───────────────────────────────────────────────────────────────
header = st.columns([1, 1.5, 1.2, 1.2, 1.2, 1.8, 0.8])
labels = ["Ticker", "Price", "Change", "Change %", "Day Range", "7D Trend", ""]
for col, label in zip(header, labels):
    col.markdown(f'<span style="font-size:11px;color:{COLOR["text_muted"]};text-transform:uppercase;'
                 f'letter-spacing:1px;">{label}</span>', unsafe_allow_html=True)

st.markdown(f'<hr style="border-color:{COLOR["border"]};margin:4px 0 8px 0;">', unsafe_allow_html=True)

for ticker in watchlist:
    row = st.columns([1, 1.5, 1.2, 1.2, 1.2, 1.8, 0.8])

    if quotes.empty or ticker not in quotes.index:
        with row[0]:
            st.markdown(f'<span style="color:{COLOR["text_main"]};font-weight:600;">{ticker}</span>',
                        unsafe_allow_html=True)
        with row[1]:
            st.markdown(f'<span style="color:{COLOR["text_muted"]};">—</span>', unsafe_allow_html=True)
        with row[6]:
            if st.button("✕", key=f"rm_{ticker}"):
                remove_from_watchlist(ticker)
                st.rerun()
        continue

    q = quotes.loc[ticker]
    price      = q["price"]
    chg        = q["change"]
    chg_pct    = q["change_pct"]
    is_up      = chg >= 0
    chg_color  = COLOR["positive"] if is_up else COLOR["negative"]
    chg_symbol = "▲" if is_up else "▼"

    # Sparkline
    hist_7d = get_history(ticker, period="7d", interval="1d")
    sparkline_fig = None
    if not hist_7d.empty:
        if isinstance(hist_7d.columns, pd.MultiIndex):
            closes = hist_7d["Close"].iloc[:, 0]
        else:
            closes = hist_7d["Close"]
        sparkline_fig = build_mini_sparkline(closes.dropna(), is_up)

    with row[0]:
        st.markdown(f'<span style="color:{COLOR["text_main"]};font-weight:700;font-size:15px;">{ticker}</span>',
                    unsafe_allow_html=True)
    with row[1]:
        st.markdown(f'<span style="color:{COLOR["text_main"]};font-size:15px;font-weight:600;">${price:,.2f}</span>',
                    unsafe_allow_html=True)
    with row[2]:
        st.markdown(f'<span style="color:{chg_color};font-weight:500;">{chg_symbol} ${abs(chg):.2f}</span>',
                    unsafe_allow_html=True)
    with row[3]:
        st.markdown(f'<span style="color:{chg_color};font-weight:500;">{chg_pct:+.2f}%</span>',
                    unsafe_allow_html=True)
    with row[4]:
        st.markdown(f'<span style="color:{COLOR["text_muted"]};font-size:12px;">—</span>',
                    unsafe_allow_html=True)
    with row[5]:
        if sparkline_fig:
            st.plotly_chart(sparkline_fig, use_container_width=True, config={"displayModeBar": False})
    with row[6]:
        if st.button("✕", key=f"rm_{ticker}", help=f"Remove {ticker}"):
            remove_from_watchlist(ticker)
            st.rerun()

    st.markdown(f'<hr style="border-color:{COLOR["border"]}22;margin:4px 0;">', unsafe_allow_html=True)

st.caption(f"Showing {len(watchlist)} tickers · Prices refreshed every 5 minutes")
logger.info("Watchlist rendered: %d tickers", len(watchlist))
