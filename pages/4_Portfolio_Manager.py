"""
pages/4_Portfolio_Manager.py — Add, remove, import/export portfolio positions.
"""
import logging
import csv
import io
from datetime import date

import pandas as pd
import streamlit as st

from config import COLOR
from data.portfolio_store import load_portfolio, add_position, remove_position, migrate_from_csv
from data.market_data import get_quote

logger = logging.getLogger(__name__)

st.set_page_config(page_title="Portfolio Manager · SAHelper Pro", page_icon="📁", layout="wide")

st.markdown('<h2 style="color:#EAEAF0;margin-bottom:4px;">📁 Portfolio Manager</h2>', unsafe_allow_html=True)
st.markdown(f'<p style="color:{COLOR["text_muted"]};margin-bottom:20px;">Add or remove positions. All data is stored locally.</p>', unsafe_allow_html=True)

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab_add, tab_positions, tab_import = st.tabs(["➕ Add Position", "📋 Current Positions", "📂 Import / Export"])

# ── Add Position ───────────────────────────────────────────────────────────────
with tab_add:
    st.markdown('<div class="section-header" style="border-left:3px solid #00C4FF;padding-left:10px;'
                'font-weight:600;font-size:15px;margin-bottom:16px;">New Position</div>',
                unsafe_allow_html=True)

    with st.form("add_pos_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            ticker  = st.text_input("Ticker Symbol *", placeholder="e.g. AAPL").upper().strip()
            shares  = st.number_input("Number of Shares *", min_value=0.001, step=0.001,
                                      format="%.3f", value=1.0)
        with c2:
            cost    = st.number_input("Cost Basis per Share ($) *", min_value=0.01,
                                      step=0.01, format="%.2f", value=100.0)
            buy_dt  = st.date_input("Purchase Date *", value=date.today())

        use_live = st.checkbox("Use current market price as cost basis", value=False)
        submitted = st.form_submit_button("✅ Add Position", use_container_width=True)

        if submitted:
            if not ticker:
                st.error("Ticker symbol is required.")
            else:
                final_cost = cost
                if use_live:
                    with st.spinner(f"Fetching price for {ticker}…"):
                        q = get_quote(ticker)
                    if q and q.get("price"):
                        final_cost = q["price"]
                        st.info(f"Using live price: ${final_cost:.2f}")
                    else:
                        st.warning("Could not fetch live price. Using entered cost basis.")

                ok = add_position(ticker, shares, buy_dt, final_cost)
                if ok:
                    total = shares * final_cost
                    st.success(
                        f"✅ Added **{shares:.3f} shares of {ticker}** @ **${final_cost:.2f}** "
                        f"(Total: ${total:,.2f})"
                    )
                else:
                    st.error("Failed to save position.")

# ── Current Positions ──────────────────────────────────────────────────────────
with tab_positions:
    positions = load_portfolio()
    if not positions:
        st.info("No positions yet. Use the **Add Position** tab to get started.")
    else:
        st.markdown(f"**{len(positions)} position(s)** in portfolio")
        for i, pos in enumerate(positions):
            col_info, col_remove = st.columns([5, 1])
            with col_info:
                st.markdown(
                    f"""
                    <div style="background:{COLOR['bg_card']};border:1px solid {COLOR['border']};
                                border-radius:10px;padding:12px 18px;margin-bottom:8px;">
                        <span style="font-size:16px;font-weight:700;color:{COLOR['text_main']};">
                            {pos['ticker']}
                        </span>
                        <span style="font-size:13px;color:{COLOR['text_muted']};margin-left:12px;">
                            {pos['shares']:.3f} shares · ${pos['cost_basis']:.2f}/share ·
                            Bought {pos.get('purchase_date','N/A')}
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with col_remove:
                if st.button(f"🗑 Remove", key=f"del_{i}_{pos['ticker']}"):
                    remove_position(pos["ticker"])
                    st.success(f"Removed {pos['ticker']}")
                    st.rerun()

# ── Import / Export ────────────────────────────────────────────────────────────
with tab_import:
    exp_col, imp_col = st.columns(2)

    with exp_col:
        st.markdown(f"**Export to CSV**")
        positions = load_portfolio()
        if positions:
            df_exp = pd.DataFrame(positions)
            csv_bytes = df_exp.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="⬇ Download portfolio.csv",
                data=csv_bytes,
                file_name="portfolio.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.info("Portfolio is empty.")

    with imp_col:
        st.markdown("**Migrate from legacy stocks.csv**")
        if st.button("Run Migration", use_container_width=True):
            n = migrate_from_csv()
            if n > 0:
                st.success(f"Migrated {n} row(s) from stocks.csv")
            else:
                st.info("stocks.csv not found or already migrated.")

logger.info("Portfolio Manager page loaded")
