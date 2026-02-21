"""
components/metric_card.py — Reusable KPI metric card for the dashboard.
"""
import streamlit as st
from config import COLOR


def metric_card(
    label: str,
    value: str,
    delta: str = "",
    delta_positive: bool | None = None,
    icon: str = "",
) -> None:
    """
    Render a styled KPI metric card.

    Args:
        label: Card title (e.g. "Total Value")
        value: Primary display value (e.g. "$142,500")
        delta: Secondary line (e.g. "+$1,200 today")
        delta_positive: True=green, False=red, None=neutral
        icon: Emoji or text icon prefix
    """
    if delta_positive is True:
        delta_color = COLOR["positive"]
        delta_icon = "▲"
    elif delta_positive is False:
        delta_color = COLOR["negative"]
        delta_icon = "▼"
    else:
        delta_color = COLOR["neutral"]
        delta_icon = ""

    delta_html = (
        f'<p class="card-delta" style="color:{delta_color}">{delta_icon} {delta}</p>'
        if delta else ""
    )

    st.markdown(
        f"""
        <div class="metric-card">
            <p class="card-label">{icon} {label}</p>
            <p class="card-value">{value}</p>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
