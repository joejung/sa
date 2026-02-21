"""
components/price_chart.py — Plotly candlestick + MA overlay chart factory.
"""
import logging
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from config import COLOR

logger = logging.getLogger(__name__)


def build_price_chart(
    df: pd.DataFrame,
    ticker: str,
    show_volume: bool = True,
    ma_windows: list[int] | None = None,
    chart_type: str = "candle",  # "candle" | "line"
) -> go.Figure:
    """
    Build a Plotly price chart with optional volume bars and moving averages.

    Args:
        df: OHLCV DataFrame (columns: Open, High, Low, Close, Volume)
        ticker: Ticker symbol for the title
        show_volume: Whether to add volume subplot
        ma_windows: List of SMA windows to overlay (e.g. [20, 50, 200])
        chart_type: "candle" for candlestick, "line" for close line

    Returns:
        Plotly Figure
    """
    if df.empty:
        fig = go.Figure()
        fig.add_annotation(text="No data available", x=0.5, y=0.5,
                           showarrow=False, font=dict(color=COLOR["text_muted"]))
        _apply_theme(fig)
        return fig

    # Flatten MultiIndex columns if present
    if isinstance(df.columns, pd.MultiIndex):
        df = df.copy()
        df.columns = df.columns.get_level_values(0)

    rows = 2 if show_volume else 1
    row_heights = [0.75, 0.25] if show_volume else [1.0]

    fig = make_subplots(
        rows=rows, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=row_heights,
    )

    # ── Price trace ───────────────────────────────────────────────────────────
    if chart_type == "candle" and all(c in df.columns for c in ["Open", "High", "Low", "Close"]):
        fig.add_trace(
            go.Candlestick(
                x=df.index,
                open=df["Open"],
                high=df["High"],
                low=df["Low"],
                close=df["Close"],
                name=ticker,
                increasing_line_color=COLOR["positive"],
                decreasing_line_color=COLOR["negative"],
                increasing_fillcolor=COLOR["positive"],
                decreasing_fillcolor=COLOR["negative"],
                line_width=1,
            ),
            row=1, col=1,
        )
    else:
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df["Close"],
                name=ticker,
                line=dict(color=COLOR["primary"], width=2),
                fill="tozeroy",
                fillcolor="rgba(0,196,255,0.07)",
            ),
            row=1, col=1,
        )

    # ── Moving averages ───────────────────────────────────────────────────────
    ma_colors = ["#FFD166", "#06D6A0", "#EF476F", "#118AB2"]
    for i, window in enumerate(ma_windows or []):
        if len(df) >= window:
            ma = df["Close"].rolling(window).mean()
            fig.add_trace(
                go.Scatter(
                    x=df.index, y=ma,
                    name=f"SMA{window}",
                    line=dict(color=ma_colors[i % len(ma_colors)], width=1.2, dash="dot"),
                    opacity=0.85,
                ),
                row=1, col=1,
            )

    # ── Volume ────────────────────────────────────────────────────────────────
    if show_volume and "Volume" in df.columns:
        colors = [
            COLOR["positive"] if df["Close"].iloc[i] >= df["Open"].iloc[i]
            else COLOR["negative"]
            for i in range(len(df))
        ] if "Open" in df.columns else [COLOR["primary"]] * len(df)

        fig.add_trace(
            go.Bar(
                x=df.index,
                y=df["Volume"],
                name="Volume",
                marker_color=colors,
                opacity=0.6,
            ),
            row=2, col=1,
        )

    _apply_theme(fig)
    fig.update_layout(
        xaxis_rangeslider_visible=False,
        height=480,
    )
    return fig


def build_mini_sparkline(closes: pd.Series, positive: bool) -> go.Figure:
    """Build a compact sparkline for watchlist rows."""
    color = COLOR["positive"] if positive else COLOR["negative"]
    fig = go.Figure(go.Scatter(
        x=list(range(len(closes))),
        y=closes.values,
        line=dict(color=color, width=1.5),
        fill="tozeroy",
        fillcolor=f"rgba({_hex_to_rgb(color)},0.15)",
    ))
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        height=50,
        showlegend=False,
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _apply_theme(fig: go.Figure) -> None:
    """Apply the dark enterprise theme to any figure."""
    fig.update_layout(
        paper_bgcolor=COLOR["bg_card"],
        plot_bgcolor=COLOR["bg_card"],
        font=dict(color=COLOR["text_main"], family="Inter, sans-serif"),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=COLOR["text_muted"]),
        ),
        xaxis=dict(
            gridcolor=COLOR["border"],
            linecolor=COLOR["border"],
            tickcolor=COLOR["border"],
            tickfont=dict(color=COLOR["text_muted"]),
        ),
        yaxis=dict(
            gridcolor=COLOR["border"],
            linecolor=COLOR["border"],
            tickcolor=COLOR["border"],
            tickfont=dict(color=COLOR["text_muted"]),
        ),
        margin=dict(l=10, r=10, t=30, b=10),
    )


def _hex_to_rgb(hex_color: str) -> str:
    """Convert #RRGGBB to 'R,G,B' string."""
    h = hex_color.lstrip("#")
    return ",".join(str(int(h[i:i+2], 16)) for i in (0, 2, 4))
