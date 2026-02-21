"""
automation.py — Seeking Alpha browser automation with stealth mode and graceful CAPTCHA handling.
Uses Playwright persistent Chromium context. Logs via structured logging + optional callback.
"""
import asyncio
import logging
import os
import random
from typing import Callable, Optional

from playwright.async_api import async_playwright, Page, BrowserContext

from config import SA_EMAIL, SA_PASSWORD

logger = logging.getLogger(__name__)

# ── Constants ──────────────────────────────────────────────────────────────────
SA_BASE          = "https://seekingalpha.com"
SA_LOGIN_URL     = f"{SA_BASE}/login"
SA_PORTFOLIOS    = f"{SA_BASE}/account/portfolios"
CAPTCHA_WAIT_S   = 5
CAPTCHA_MAX_WAITS = 24           # 24 × 5 s = 2 min
NAVIGATION_TIMEOUT = 60_000      # ms

# Human-like behaviour ranges (ms)
_TYPE_DELAY = (40, 110)
_MOVE_DELAY = (200, 600)


class SeekingAlphaAutomation:
    """
    Browser automation for Seeking Alpha.

    Stealth techniques applied:
    - Persistent Chromium context (cookie/session reuse)
    - Randomised typing speed to mimic human input
    - navigator.webdriver property masked via init script
    - Randomised viewport and user-agent
    - Graceful CAPTCHA wait loop (up to 2 min, then raises)
    """

    def __init__(self, log_fn: Optional[Callable[[str], None]] = None) -> None:
        self.browser_context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.playwright = None
        self._log_fn = log_fn   # optional UI callback (e.g. Streamlit text area)

    # ── Internal helpers ───────────────────────────────────────────────────────

    def _log(self, msg: str) -> None:
        logger.info(msg)
        if self._log_fn:
            self._log_fn(f"[INFO] {msg}")

    def _warn(self, msg: str) -> None:
        logger.warning(msg)
        if self._log_fn:
            self._log_fn(f"[WARN] {msg}")

    def _err(self, msg: str) -> None:
        logger.error(msg)
        if self._log_fn:
            self._log_fn(f"[ERROR] {msg}")

    async def _human_type(self, locator, text: str) -> None:
        """Type text character-by-character with randomised delay."""
        for char in text:
            await locator.type(char, delay=random.randint(*_TYPE_DELAY))

    async def _random_pause(self) -> None:
        """Short random pause simulating human think-time."""
        await asyncio.sleep(random.uniform(0.4, 1.2))

    async def _mask_webdriver(self) -> None:
        """Inject JS to hide the navigator.webdriver flag."""
        await self.browser_context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

    # ── Public API ─────────────────────────────────────────────────────────────

    async def start_browser(self, headless: bool = False) -> None:
        """Start persistent Chromium session with stealth settings."""
        self._log("Starting browser (stealth mode)")
        self.playwright = await async_playwright().start()

        user_data_dir = os.path.abspath("user_data")
        os.makedirs(user_data_dir, exist_ok=True)

        # Randomise viewport slightly so fingerprint varies
        width  = 1280 + random.randint(-40, 40)
        height = 720  + random.randint(-20, 20)
        
        # Load optional proxy from environment
        proxy_url = os.environ.get("SA_PROXY_URL")
        proxy_settings = {"server": proxy_url} if proxy_url else None

        self.browser_context = await self.playwright.chromium.launch_persistent_context(
            user_data_dir,
            headless=headless,
            viewport={"width": width, "height": height},
            proxy=proxy_settings,
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/121.0.0.0 Safari/537.36"
            ),
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage",
            ],
            ignore_default_args=["--enable-automation"],
        )

        await self._mask_webdriver()
        self.page = self.browser_context.pages[0] if self.browser_context.pages else await self.browser_context.new_page()
        self._log(f"Browser ready — viewport {width}×{height}")

    async def login_google(self) -> bool:
        """
        Check session validity then log in with email/password if needed.
        Returns True if already logged in or login succeeded.
        """
        self._log("Checking session at portfolios page…")
        await self.page.goto(SA_PORTFOLIOS, timeout=NAVIGATION_TIMEOUT)
        await self.page.wait_for_timeout(3000)

        content = await self.page.content()
        title   = await self.page.title()

        if "Create Portfolio" in content or "My Portfolios" in content:
            self._log("Session valid — already logged in.")
            return True

        self._log("Not logged in. Starting credential login…")

        if not SA_EMAIL or not SA_PASSWORD:
            self._err("SA_EMAIL / SA_PASSWORD not set in .env")
            return False

        await self.page.goto(SA_LOGIN_URL, timeout=NAVIGATION_TIMEOUT)
        await self._random_pause()

        try:
            # Step 1: Enter email
            email_loc = self.page.locator("input[name='email'], input[type='email']")
            if await email_loc.count() > 0:
                await email_loc.first.click()
                await self._human_type(email_loc.first, SA_EMAIL)
                await self._random_pause()
                await self.page.keyboard.press("Enter")
                self._log("Email submitted")

            await self.page.wait_for_timeout(2000)

            # Step 2: Enter password
            pw_loc = self.page.locator("input[name='password'], input[type='password']")
            if await pw_loc.count() > 0:
                await pw_loc.first.click()
                await self._human_type(pw_loc.first, SA_PASSWORD)
                await self._random_pause()
                await self.page.keyboard.press("Enter")
                self._log("Password submitted — waiting for navigation…")

            await self._wait_for_captcha_or_success()
            self._log("Login successful")
            return True

        except Exception:
            self._err("Login failed")
            logger.error("Login exception", exc_info=True)
            return False

    async def _wait_for_captcha_or_success(self) -> None:
        """
        Poll the page until either:
        - Redirected to portfolios (success), or
        - CAPTCHA/login issues detected (warn + wait for human resolution)
        Raises TimeoutError after CAPTCHA_MAX_WAITS × CAPTCHA_WAIT_S seconds.
        """
        for attempt in range(CAPTCHA_MAX_WAITS):
            try:
                await self.page.wait_for_url(
                    f"**{SA_PORTFOLIOS}**",
                    timeout=CAPTCHA_WAIT_S * 1000,
                )
                return  # success
            except Exception:
                pass

            content = await self.page.content()
            if any(kw in content for kw in [
                "prove you are not a robot",
                "Access to this page has been denied",
                "cf-challenge",
                "Cloudflare",
            ]):
                self._warn(
                    f"⚠ CAPTCHA detected (attempt {attempt+1}/{CAPTCHA_MAX_WAITS}) — "
                    "Please solve it in the browser window."
                )
            elif "Create Portfolio" in content or "My Portfolios" in content:
                return  # landed on portfolio page without URL match
            else:
                self._log(f"Waiting for redirect… ({attempt+1}/{CAPTCHA_MAX_WAITS})")

        raise TimeoutError(
            "Timed out waiting for login. CAPTCHA may not have been resolved in time."
        )

    async def copy_portfolio(self, source: str = "Own", dest: str = "Own-Test") -> bool:
        """
        Attempt to copy a portfolio by name.
        Navigates to portfolios page, waits for load, then creates destination portfolio.
        Returns True on apparent success.
        """
        self._log(f"Navigating to portfolios to copy '{source}' → '{dest}'")
        await self.page.goto(SA_PORTFOLIOS, timeout=NAVIGATION_TIMEOUT)

        # Wait for real page — handle CAPTCHA gracefully
        for _ in range(CAPTCHA_MAX_WAITS):
            content = await self.page.content()
            if "Create Portfolio" in content or source in content:
                break
            if any(kw in content for kw in ["robot", "Cloudflare", "cf-challenge"]):
                self._warn("CAPTCHA on portfolios page — waiting for manual resolution…")
            await self.page.wait_for_timeout(CAPTCHA_WAIT_S * 1000)

        await self.page.screenshot(path="debug_portfolios.png")
        self._log("Screenshot saved to debug_portfolios.png")

        try:
            create_btn = self.page.get_by_text("Create Portfolio", exact=False)
            if await create_btn.count() > 0:
                await create_btn.first.click()
                await self.page.wait_for_timeout(1500)

                name_input = self.page.locator("input[type='text']")
                if await name_input.count() > 0:
                    await self._human_type(name_input.first, dest)
                    self._log(f"Typed portfolio name '{dest}'")

                submit = self.page.locator(
                    "button[type='submit'], button:has-text('Create'), button:has-text('Save')"
                )
                if await submit.count() > 0:
                    await submit.first.click()
                    self._log(f"Portfolio '{dest}' creation submitted")
                    return True
            else:
                self._warn("'Create Portfolio' button not found")
        except Exception:
            self._err("Portfolio copy failed")
            logger.error("copy_portfolio exception", exc_info=True)

        return False

    async def close(self) -> None:
        """Close browser context and Playwright."""
        if self.browser_context:
            await self.browser_context.close()
            self._log("Browser closed")
        if self.playwright:
            await self.playwright.stop()
