"""
app.py — Main Streamlit entry point for SAHelper Pro.
Run with: streamlit run app.py
"""
import asyncio
import logging
import sys
import streamlit as st

from config import APP_NAME, APP_ICON, COLOR, setup_logging

# ── Init logging once ──────────────────────────────────────────────────────────
setup_logging()
logger = logging.getLogger(__name__)

# ── Page config (MUST be first Streamlit call) ─────────────────────────────────
st.set_page_config(
    page_title=APP_NAME,
    page_icon=APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global dark enterprise CSS ─────────────────────────────────────────────────
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {{
    font-family: 'Inter', sans-serif;
    background-color: #0D0F1C;
    color: {COLOR['text_main']};
}}

/* Sidebar */
[data-testid="stSidebar"] {{
    background-color: {COLOR['bg_sidebar']};
    border-right: 1px solid {COLOR['border']};
}}
[data-testid="stSidebar"] .st-emotion-cache-1cypcdb {{
    background-color: {COLOR['bg_sidebar']};
}}

/* Hide default Streamlit branding */
#MainMenu, footer, header {{ visibility: hidden; }}

/* Top navigation bar */
.topbar {{
    display: flex; align-items: center; gap: 12px;
    padding: 10px 0 18px 0;
    border-bottom: 1px solid {COLOR['border']};
    margin-bottom: 20px;
}}
.topbar-logo {{
    font-size: 22px; font-weight: 700; color: {COLOR['primary']};
    letter-spacing: -0.5px;
}}
.topbar-sub {{
    font-size: 12px; color: {COLOR['text_muted']};
    text-transform: uppercase; letter-spacing: 1px;
}}

/* Metric cards */
.metric-card {{
    background: {COLOR['bg_card']};
    border: 1px solid {COLOR['border']};
    border-radius: 12px;
    padding: 18px 22px;
    transition: border-color 0.2s;
}}
.metric-card:hover {{ border-color: {COLOR['primary']}44; }}
.card-label {{
    font-size: 11px; text-transform: uppercase; letter-spacing: 1px;
    color: {COLOR['text_muted']}; margin: 0 0 4px 0;
}}
.card-value {{
    font-size: 26px; font-weight: 700; color: {COLOR['text_main']};
    margin: 0 0 2px 0; line-height: 1.1;
}}
.card-delta {{
    font-size: 13px; margin: 0; font-weight: 500;
}}

/* Tables */
.stDataFrame {{ border-radius: 10px; overflow: hidden; }}

/* Buttons */
.stButton > button {{
    background: linear-gradient(135deg, {COLOR['primary']}22, {COLOR['primary']}11);
    border: 1px solid {COLOR['primary']}55;
    color: {COLOR['primary']};
    border-radius: 8px;
    font-weight: 500;
    transition: all 0.2s;
}}
.stButton > button:hover {{
    background: {COLOR['primary']}33;
    border-color: {COLOR['primary']};
    color: white;
}}

/* Tabs */
[data-testid="stTab"] > button {{
    color: {COLOR['text_muted']};
    font-weight: 500;
}}
[data-testid="stTab"] > button[aria-selected="true"] {{
    color: {COLOR['primary']};
    border-bottom: 2px solid {COLOR['primary']};
}}

/* Section headers */
.section-header {{
    font-size: 16px; font-weight: 600; color: {COLOR['text_main']};
    border-left: 3px solid {COLOR['primary']};
    padding-left: 10px;
    margin: 20px 0 12px 0;
}}

/* Positive / negative tags */
.tag-pos {{ color: {COLOR['positive']}; font-weight: 600; }}
.tag-neg {{ color: {COLOR['negative']}; font-weight: 600; }}
.tag-neu {{ color: {COLOR['neutral']}; }}

/* News cards */
.news-card {{
    background: {COLOR['bg_card']};
    border: 1px solid {COLOR['border']};
    border-radius: 10px;
    padding: 14px 18px;
    margin-bottom: 10px;
    transition: border-color 0.2s;
}}
.news-card:hover {{ border-color: {COLOR['primary']}55; }}
.news-title {{ font-size: 14px; font-weight: 500; color: {COLOR['text_main']}; margin: 0 0 4px 0; }}
.news-meta  {{ font-size: 11px; color: {COLOR['text_muted']}; margin: 0; }}
</style>
""", unsafe_allow_html=True)

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"""
    <div style="padding: 10px 0 20px 0;">
        <div style="font-size:24px; font-weight:700; color:{COLOR['primary']}>
            {APP_ICON} {APP_NAME}
        </div>
        <div style="font-size:11px; color:{COLOR['text_muted']}; letter-spacing:1px;">
            PORTFOLIO INTELLIGENCE
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    # Portfolio quick stats in sidebar
    try:
        from data.portfolio_store import load_portfolio, get_pnl
        from data.market_data import get_bulk_quotes
        positions = load_portfolio()
        if positions:
            tickers = list({p["ticker"] for p in positions})
            quotes = get_bulk_quotes(tickers)
            live = {t: float(quotes.loc[t, "price"]) for t in tickers if t in quotes.index}
            pnl_df = get_pnl(positions, live)
            total_val = pnl_df["current_value"].sum()
            total_pnl = pnl_df["pnl"].sum()
            is_up = total_pnl >= 0
            pnl_color = COLOR["positive"] if is_up else COLOR["negative"]
            pnl_sign = "+" if is_up else ""
            st.markdown(f"""
            <div style="background:{COLOR['bg_card']};border:1px solid {COLOR['border']};
                        border-radius:10px;padding:14px 16px;margin-bottom:10px;">
                <p style="font-size:10px;color:{COLOR['text_muted']};text-transform:uppercase;
                           letter-spacing:1px;margin:0 0 2px 0;">Portfolio Value</p>
                <p style="font-size:20px;font-weight:700;color:{COLOR['text_main']};margin:0;">
                    ${total_val:,.0f}
                </p>
                <p style="font-size:13px;font-weight:500;color:{pnl_color};margin:2px 0 0 0;">
                    {pnl_sign}${total_pnl:,.0f} total P&L
                </p>
            </div>
            """, unsafe_allow_html=True)
    except Exception:
        pass

    st.page_link("app.py", label="🏠 Home")
    st.page_link("pages/1_Dashboard.py", label="📊 Dashboard")
    st.page_link("pages/2_Stock_Analyzer.py", label="🔍 Stock Analyzer")
    st.page_link("pages/3_Watchlist.py", label="👁 Watchlist")
    st.page_link("pages/4_Portfolio_Manager.py", label="📁 Portfolio Manager")
    st.page_link("pages/5_SA_Sync.py", label="🔗 SA Sync")

# ── Home landing page ──────────────────────────────────────────────────────────
st.markdown(f"""
<div class="topbar">
    <div>
        <div class="topbar-logo">{APP_ICON} {APP_NAME}</div>
        <div class="topbar-sub">Portfolio Intelligence Platform</div>
    </div>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<p style="font-size:15px; color:#8A8FA8; max-width:640px; line-height:1.7;">
    Your personal investment command center. Track your portfolio performance,
    analyze individual stocks, manage your watchlist, and sync with Seeking Alpha —
    all in one place.
</p>
""", unsafe_allow_html=True)

col1, col2, col3, col4 = st.columns(4)
links = [
    ("col1", "📊 Dashboard", "View your portfolio P&L and allocation", "pages/1_Dashboard.py"),
    ("col2", "🔍 Stock Analyzer", "Deep-dive into any stock with charts & fundamentals", "pages/2_Stock_Analyzer.py"),
    ("col3", "👁 Watchlist", "Monitor live quotes for your tracked tickers", "pages/3_Watchlist.py"),
    ("col4", "🔗 SA Sync", "Sync portfolios with Seeking Alpha", "pages/5_SA_Sync.py"),
]
for col, col_obj in zip(["col1","col2","col3","col4"], [col1,col2,col3,col4]):
    match = next(l for l in links if l[0] == col)
    with col_obj:
        st.markdown(f"""
        <a href="{match[3]}" style="text-decoration:none;">
        <div class="metric-card" style="cursor:pointer;min-height:110px;">
            <p class="card-value" style="font-size:22px;">{match[1]}</p>
            <p class="card-label" style="text-transform:none;font-size:13px;color:#8A8FA8;">
                {match[2]}
            </p>
        </div>
        </a>
        """, unsafe_allow_html=True)

logger.info("SAHelper Pro home page loaded")
