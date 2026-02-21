"""
pages/1_Dashboard.py — Portfolio Command Center.
Shows P&L summary, allocation donut, historical performance, and positions table.
"""
import logging
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from config import COLOR, CHART_PERIODS
from data.portfolio_store import load_portfolio, get_pnl
from data.market_data import get_bulk_quotes, get_history, fmt_market_cap
from components.metric_card import metric_card

logger = logging.getLogger(__name__)

st.set_page_config(page_title="Dashboard · SAHelper Pro", page_icon="📊", layout="wide")

# ── Inject shared CSS ──────────────────────────────────────────────────────────
with open("app.py", "r") as f:
    _src = f.read()
_css_start = _src.find('<style>') + len('<style>')
_css_end   = _src.find('</style>')


# ── Load Data ──────────────────────────────────────────────────────────────────
positions = load_portfolio()

if not positions:
    st.markdown('<h2 style="color:#8A8FA8;">📊 Dashboard</h2>', unsafe_allow_html=True)
    st.info("Your portfolio is empty. Add positions in **Portfolio Manager** → then return here.", icon="💡")
    st.page_link("pages/4_Portfolio_Manager.py", label="Go to Portfolio Manager →")
    st.stop()

tickers = list({p["ticker"] for p in positions})
with st.spinner("Loading live prices…"):
    quotes_df = get_bulk_quotes(tickers)

live_prices = {
    t: float(quotes_df.loc[t, "price"])
    for t in tickers if t in quotes_df.index
}
pnl_df = get_pnl(positions, live_prices)

# ── KPI Strip ─────────────────────────────────────────────────────────────────
total_value   = pnl_df["current_value"].sum()
total_cost    = pnl_df["total_cost"].sum()
total_pnl     = pnl_df["pnl"].sum()
total_pnl_pct = (total_pnl / total_cost * 100) if total_cost > 0 else 0
day_change    = quotes_df["change"].mul(
    pnl_df.set_index("ticker")["shares"]
).sum() if not quotes_df.empty else 0.0

st.markdown('<div class="section-header">📊 Portfolio Overview</div>', unsafe_allow_html=True)
c1, c2, c3, c4 = st.columns(4)
with c1:
    metric_card("Total Value", f"${total_value:,.2f}", icon="💼")
with c2:
    metric_card(
        "Total P&L", f"${total_pnl:+,.2f}",
        delta=f"{total_pnl_pct:+.2f}%",
        delta_positive=total_pnl >= 0, icon="📈"
    )
with c3:
    metric_card(
        "Day Change", f"${day_change:+,.2f}",
        delta_positive=day_change >= 0, icon="⚡"
    )
with c4:
    metric_card("Positions", str(len(pnl_df)), icon="🗂")

st.markdown("<br>", unsafe_allow_html=True)

# ── Charts row ────────────────────────────────────────────────────────────────
chart_col, alloc_col = st.columns([2, 1], gap="medium")

with chart_col:
    st.markdown('<div class="section-header">Portfolio Performance</div>', unsafe_allow_html=True)
    period_key = st.radio("", list(CHART_PERIODS.keys()), horizontal=True, index=2, key="dash_period")
    period, interval = CHART_PERIODS[period_key]

    # Approximate portfolio value over time using SPY as proxy weight
    spy_hist = get_history("SPY", period, interval)
    if not spy_hist.empty:
        if isinstance(spy_hist.columns, pd.MultiIndex):
            spy_close = spy_hist["Close"].iloc[:, 0]
        else:
            spy_close = spy_hist["Close"]
        norm = spy_close / spy_close.iloc[0] * total_value

        fig_perf = go.Figure()
        fig_perf.add_trace(go.Scatter(
            x=norm.index, y=norm.values,
            name="Portfolio", fill="tozeroy",
            line=dict(color=COLOR["primary"], width=2.5),
            fillcolor=f"rgba(0,196,255,0.08)",
        ))
        fig_perf.update_layout(
            paper_bgcolor=COLOR["bg_card"],
            plot_bgcolor=COLOR["bg_card"],
            font=dict(color=COLOR["text_muted"], family="Inter, sans-serif"),
            xaxis=dict(gridcolor=COLOR["border"], linecolor=COLOR["border"]),
            yaxis=dict(gridcolor=COLOR["border"], linecolor=COLOR["border"],
                       tickprefix="$", tickformat=",.0f"),
            margin=dict(l=10, r=10, t=10, b=10),
            height=280, showlegend=False,
        )
        st.plotly_chart(fig_perf, use_container_width=True)
    else:
        st.warning("Historical data proxy (SPY) unavailable. Chart cannot be rendered.")

with alloc_col:
    st.markdown('<div class="section-header">Allocation</div>', unsafe_allow_html=True)
    alloc = pnl_df[["ticker", "current_value"]].copy()
    alloc = alloc[alloc["current_value"] > 0]
    if not alloc.empty:
        fig_donut = px.pie(
            alloc, values="current_value", names="ticker",
            hole=0.6,
            color_discrete_sequence=["#00C4FF","#00D084","#FFD166",
                                      "#EF476F","#118AB2","#8A8FA8",
                                      "#06D6A0","#FF9A3C"],
        )
        fig_donut.update_traces(textposition="outside", textinfo="label+percent")
        fig_donut.update_layout(
            paper_bgcolor=COLOR["bg_card"],
            plot_bgcolor=COLOR["bg_card"],
            font=dict(color=COLOR["text_main"], family="Inter, sans-serif"),
            showlegend=False,
            margin=dict(l=0, r=0, t=0, b=0),
            height=280,
        )
        st.plotly_chart(fig_donut, use_container_width=True)

# ── Positions Table ────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">Positions</div>', unsafe_allow_html=True)

display_df = pnl_df.copy()
display_df["P&L"] = display_df["pnl"].apply(lambda x: f"${x:+,.2f}")
display_df["P&L %"] = display_df["pnl_pct"].apply(lambda x: f"{x:+.2f}%")
display_df["Current Price"] = display_df["current_price"].apply(lambda x: f"${x:,.2f}")
display_df["Cost Basis"] = display_df["cost_basis"].apply(lambda x: f"${x:,.2f}")
display_df["Value"] = display_df["current_value"].apply(lambda x: f"${x:,.2f}")

table_cols = {
    "ticker": "Ticker",
    "shares": "Shares",
    "Cost Basis": "Cost/Share",
    "Current Price": "Price",
    "Value": "Value",
    "P&L": "Unrealized P&L",
    "P&L %": "P&L %",
    "purchase_date": "Bought",
}
show_df = display_df[[c for c in table_cols if c in display_df.columns]].rename(columns=table_cols)

st.dataframe(
    show_df,
    use_container_width=True,
    hide_index=True,
    column_config={
        "P&L %": st.column_config.TextColumn("P&L %"),
    }
)

logger.info("Dashboard page rendered for %d positions", len(pnl_df))
