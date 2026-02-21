"""
pages/2_Stock_Analyzer.py — Single-stock deep dive with chart, fundamentals, financials, news.
"""
import logging
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config import COLOR, CHART_PERIODS
from data.market_data import get_quote, get_history, get_financials, get_news, fmt_market_cap
from data.portfolio_store import add_position
from components.price_chart import build_price_chart
from components.metric_card import metric_card
from datetime import date

logger = logging.getLogger(__name__)

st.set_page_config(page_title="Stock Analyzer · SAHelper Pro", page_icon="🔍", layout="wide")

# ── Header / Search ────────────────────────────────────────────────────────────
st.markdown('<h2 style="color:#EAEAF0;margin-bottom:4px;">🔍 Stock Analyzer</h2>', unsafe_allow_html=True)
st.markdown('<p style="color:#6B7280;margin-bottom:20px;">Search any ticker for a full fundamental and technical deep‑dive.</p>', unsafe_allow_html=True)

col_search, col_period = st.columns([2, 3])
with col_search:
    ticker_input = st.text_input("Ticker Symbol", value="AAPL", placeholder="e.g. AAPL, MSFT, NVDA",
                                 label_visibility="collapsed").upper().strip()
with col_period:
    period_key = st.radio("", list(CHART_PERIODS.keys()), horizontal=True, index=2, key="sa_period")

if not ticker_input:
    st.stop()

ticker = ticker_input
period, interval = CHART_PERIODS[period_key]

with st.spinner(f"Loading {ticker}…"):
    quote   = get_quote(ticker)
    hist    = get_history(ticker, period, interval)
    news    = get_news(ticker)

if not quote:
    st.error(f"Could not load data for **{ticker}**. Please check the symbol and try again.")
    st.stop()

# ── Price Header ───────────────────────────────────────────────────────────────
price       = quote.get("price", 0)
change      = quote.get("change", 0)
change_pct  = quote.get("change_pct", 0)
is_up       = change >= 0
chg_color   = COLOR["positive"] if is_up else COLOR["negative"]
chg_sign    = "▲" if is_up else "▼"

st.markdown(f"""
<div style="display:flex;align-items:baseline;gap:18px;margin:12px 0 20px 0;flex-wrap:wrap;">
    <span style="font-size:28px;font-weight:700;color:{COLOR['text_main']};">{quote.get('name','')}</span>
    <span style="font-size:14px;color:{COLOR['text_muted']};background:{COLOR['bg_card']};
                 border:1px solid {COLOR['border']};border-radius:6px;padding:2px 10px;">{ticker}</span>
    <span style="font-size:32px;font-weight:700;color:{COLOR['text_main']};">${price:,.2f}</span>
    <span style="font-size:18px;font-weight:600;color:{chg_color};">
        {chg_sign} ${abs(change):.2f} ({change_pct:+.2f}%)
    </span>
    <span style="font-size:12px;color:{COLOR['text_muted']};">· {quote.get('sector','N/A')} · {quote.get('industry','N/A')}</span>
</div>
""", unsafe_allow_html=True)

# ── KPI Bar ────────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5, k6 = st.columns(6)
kpis = [
    (k1, "Market Cap",  fmt_market_cap(quote.get("market_cap"))),
    (k2, "P/E Ratio",   f"{quote.get('pe_ratio'):.1f}" if quote.get("pe_ratio") else "N/A"),
    (k3, "EPS (TTM)",   f"${quote.get('eps'):.2f}" if quote.get("eps") else "N/A"),
    (k4, "52W High",    f"${quote.get('week52_high'):,.2f}" if quote.get("week52_high") else "N/A"),
    (k5, "52W Low",     f"${quote.get('week52_low'):,.2f}" if quote.get("week52_low") else "N/A"),
    (k6, "Beta",        f"{quote.get('beta'):.2f}" if quote.get("beta") else "N/A"),
]
for col, label, val in kpis:
    with col:
        metric_card(label, val)

st.markdown("<br>", unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_chart, tab_fundamentals, tab_financials, tab_news, tab_add = st.tabs(
    ["📈 Chart", "📋 Fundamentals", "💰 Financials", "📰 News", "➕ Add to Portfolio"]
)

# ── Chart Tab ─────────────────────────────────────────────────────────────────
with tab_chart:
    if hist is None or hist.empty:
        st.warning(f"No historical chart data available for {ticker}.")
    else:
        chart_col_opts, _ = st.columns([3, 1])
        with chart_col_opts:
            chart_type = st.radio("Chart Type", ["Candle", "Line"], horizontal=True, key="chart_type")
            show_mas   = st.multiselect("Moving Averages", [20, 50, 200], default=[20, 50], key="mas")
        try:
            fig = build_price_chart(
                hist, ticker,
                show_volume=True,
                ma_windows=show_mas,
                chart_type="candle" if chart_type == "Candle" else "line",
            )
            st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(f"Error rendering chart: {str(e)}")

# ── Fundamentals Tab ──────────────────────────────────────────────────────────
with tab_fundamentals:
    desc = quote.get("description", "")
    if desc:
        st.markdown(f'<p style="color:{COLOR["text_muted"]};font-size:13px;line-height:1.7;">{desc[:600]}…</p>',
                    unsafe_allow_html=True)

    f1, f2 = st.columns(2)
    div_yield = quote.get("dividend_yield")
    fund_items = [
        ("Dividend Yield", f"{div_yield*100:.2f}%" if div_yield else "N/A"),
        ("Day High",  f"${quote.get('day_high',0):,.2f}"),
        ("Day Low",   f"${quote.get('day_low',0):,.2f}"),
        ("Website",   quote.get("website", "N/A")),
    ]
    for i, (label, val) in enumerate(fund_items):
        with f1 if i % 2 == 0 else f2:
            st.markdown(f"""
            <div style="display:flex;justify-content:space-between;padding:10px 0;
                        border-bottom:1px solid {COLOR['border']};">
                <span style="color:{COLOR['text_muted']};font-size:13px;">{label}</span>
                <span style="color:{COLOR['text_main']};font-weight:500;font-size:13px;">{val}</span>
            </div>
            """, unsafe_allow_html=True)

# ── Financials Tab ────────────────────────────────────────────────────────────
with tab_financials:
    with st.spinner("Loading financials…"):
        fins = get_financials(ticker)

    income = fins.get("income", pd.DataFrame())
    if income is not None and not income.empty:
        rev_row  = income.loc["Total Revenue"]     if "Total Revenue"     in income.index else None
        ni_row   = income.loc["Net Income"]         if "Net Income"         in income.index else None
        gi_row   = income.loc["Gross Profit"]       if "Gross Profit"       in income.index else None

        cols_plot = income.columns[:4][::-1]
        fig_fin = go.Figure()
        colors_fin = [COLOR["primary"], COLOR["positive"], COLOR["negative"]]
        for idx_name, row, color in [
            ("Revenue",      rev_row,  colors_fin[0]),
            ("Net Income",   ni_row,   colors_fin[1]),
            ("Gross Profit", gi_row,   colors_fin[2]),
        ]:
            if row is not None:
                vals = [row.get(c, 0) / 1e9 for c in cols_plot]
                fig_fin.add_trace(go.Bar(
                    name=idx_name, x=[str(c)[:7] for c in cols_plot], y=vals,
                    marker_color=color,
                ))
        fig_fin.update_layout(
            barmode="group",
            paper_bgcolor=COLOR["bg_card"],
            plot_bgcolor=COLOR["bg_card"],
            font=dict(color=COLOR["text_muted"], family="Inter,sans-serif"),
            xaxis=dict(gridcolor=COLOR["border"]),
            yaxis=dict(gridcolor=COLOR["border"], ticksuffix="B", title="USD Billions"),
            legend=dict(bgcolor="rgba(0,0,0,0)"),
            margin=dict(l=10, r=10, t=30, b=10),
            height=320,
        )
        st.plotly_chart(fig_fin, use_container_width=True)
    else:
        st.info("Financial data not available for this ticker.")

# ── News Tab ──────────────────────────────────────────────────────────────────
with tab_news:
    if not news:
        st.info("No recent news found.")
    else:
        for item in news:
            title = item.get("title", "")
            pub   = item.get("publisher", "")
            link  = item.get("link", "#")
            pub_d = item.get("published", "")[:10] if item.get("published") else ""
            st.markdown(f"""
            <div class="news-card">
                <p class="news-title"><a href="{link}" target="_blank"
                   style="color:{COLOR['text_main']};text-decoration:none;">{title}</a></p>
                <p class="news-meta">{pub} · {pub_d}</p>
            </div>
            """, unsafe_allow_html=True)

# ── Add to Portfolio Tab ──────────────────────────────────────────────────────
with tab_add:
    st.markdown(f"<h4 style='color:{COLOR['text_main']};'>Add {ticker} to Your Portfolio</h4>",
                unsafe_allow_html=True)
    with st.form("add_position_form"):
        shares    = st.number_input("Number of Shares", min_value=0.001, value=1.0, step=0.001, format="%.3f")
        cost      = st.number_input("Cost Basis per Share ($)", min_value=0.01, value=float(price), step=0.01)
        buy_date  = st.date_input("Purchase Date", value=date.today())
        submitted = st.form_submit_button("✅ Add Position")
        if submitted:
            add_position(ticker, shares, buy_date, cost)
            st.success(f"Added {shares:.3f} shares of **{ticker}** at **${cost:.2f}**")

logger.info("Stock Analyzer loaded: %s", ticker)
