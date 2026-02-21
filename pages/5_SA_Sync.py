"""
pages/5_SA_Sync.py — Seeking Alpha Automation Controls.
Runs Playwright automation tasks via async bridge from Streamlit.
"""
import asyncio
import io
import logging
import sys
import threading
import streamlit as st

from config import COLOR, SA_EMAIL

logger = logging.getLogger(__name__)

st.set_page_config(page_title="SA Sync · SAHelper Pro", page_icon="🔗", layout="wide")

st.markdown('<h2 style="color:#EAEAF0;margin-bottom:4px;">🔗 SA Sync</h2>', unsafe_allow_html=True)
st.markdown(f'<p style="color:{COLOR["text_muted"]};margin-bottom:20px;">'
            f'Automate Seeking Alpha: login, copy portfolios, and sync holdings.</p>',
            unsafe_allow_html=True)

# ── Status badge ───────────────────────────────────────────────────────────────
email_display = SA_EMAIL if SA_EMAIL else "Not configured"
st.markdown(f"""
<div style="background:{COLOR['bg_card']};border:1px solid {COLOR['border']};border-radius:10px;
            padding:14px 20px;margin-bottom:20px;display:flex;align-items:center;gap:16px;">
    <div style="width:10px;height:10px;border-radius:50%;background:#FFD166;"></div>
    <div>
        <div style="font-size:13px;color:{COLOR['text_main']};font-weight:500;">
            Seeking Alpha Account
        </div>
        <div style="font-size:12px;color:{COLOR['text_muted']};">{email_display}</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ── Log output area ────────────────────────────────────────────────────────────
log_container = st.empty()
_log_lines: list[str] = []


def _append_log(msg: str) -> None:
    _log_lines.append(msg)
    log_container.code("\n".join(_log_lines[-30:]), language="bash")


# ── Async runner helper ────────────────────────────────────────────────────────
def _run_async(coro) -> str:
    """Run a coroutine in a new event loop (safe for Streamlit threads)."""
    result = {"out": "", "error": ""}

    def _target():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result["out"] = loop.run_until_complete(coro)
        except Exception as exc:
            result["error"] = str(exc)
            logger.error("Async task failed", exc_info=True)
        finally:
            loop.close()

    t = threading.Thread(target=_target)
    t.start()
    t.join(timeout=120)
    return result["error"] or result["out"]


# ── Action buttons ─────────────────────────────────────────────────────────────
col1, col2, col3 = st.columns(3)

with col1:
    if st.button("🔐 Login to Seeking Alpha", use_container_width=True):
        _append_log("[INFO] Starting browser...")
        st.info("Opening Chromium browser. Complete any CAPTCHA manually if prompted.")

        from automation import SeekingAlphaAutomation

        async def _login():
            sa = SeekingAlphaAutomation(log_fn=_append_log)
            await sa.start_browser(headless=False)
            await sa.login_google()
            await sa.close()
            return "Login complete"

        err = _run_async(_login())
        if err:
            st.error(f"Error: {err}")
            _append_log(f"[ERROR] {err}")
        else:
            st.success("✅ Login flow completed. Session saved.")
            _append_log("[INFO] Login flow completed.")

with col2:
    if st.button("📋 Copy Portfolio (Own → Own-Test)", use_container_width=True):
        _append_log("[INFO] Starting portfolio copy...")

        from automation import SeekingAlphaAutomation

        async def _copy():
            sa = SeekingAlphaAutomation(log_fn=_append_log)
            await sa.start_browser(headless=False)
            await sa.login_google()
            await sa.copy_portfolio()
            await sa.close()
            return "Done"

        err = _run_async(_copy())
        if err:
            st.error(f"Error: {err}")
        else:
            st.success("✅ Portfolio copy triggered.")

with col3:
    headless_mode = st.toggle("🫥 Headless Mode", value=False,
                               help="Run browser in background (no visible window)")

# ── Captcha notice ─────────────────────────────────────────────────────────────
st.markdown(f"""
<div style="background:#1e1a2e;border:1px solid #FFD16655;border-radius:10px;
            padding:14px 18px;margin-top:16px;">
    <p style="color:#FFD166;font-size:13px;font-weight:600;margin:0 0 4px 0;">⚠ CAPTCHA Handling</p>
    <p style="color:{COLOR['text_muted']};font-size:12px;margin:0;line-height:1.6;">
        If Seeking Alpha presents a CAPTCHA, a visible browser window will open.
        Solve it manually — the session will be saved and reused automatically next time.
        The system waits up to <strong>2 minutes</strong> for manual resolution before timing out.
    </p>
</div>
""", unsafe_allow_html=True)

# ── Log panel ─────────────────────────────────────────────────────────────────
st.markdown('<div style="margin-top:20px;font-size:13px;color:#6B7280;">Automation Log</div>',
            unsafe_allow_html=True)
if not _log_lines:
    log_container.code("Ready. Press a button above to start an automation task.", language="bash")

logger.info("SA Sync page loaded")
