---
name: logging_standard
description: Standardized structured logging for all Python files in this project. Apply this skill to replace bare print() calls with proper Python logging, using consistent log levels, format, and file output.
---

# Skill: Logging Standard

## Rule

**All Python files must use the `logging` module. No bare `print()` calls in production code.**

(Exception: `debug_run.py` and Streamlit placeholder scripts may use `print` during active development, but must be migrated before merging.)

## Logger Setup

Every Python module must set up its logger at the top of the file, immediately after imports:

```python
import logging

logger = logging.getLogger(__name__)
```

**Never** call `logging.basicConfig()` inside a module — only do that in the application entry point.

## Entry Point Configuration

In `main.py` or `app.py` (the entry point), configure logging once:

```python
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),                      # Console
        logging.FileHandler("logs/sahelper.log", encoding="utf-8"),  # File
    ],
)
```

Create the `logs/` directory if it does not exist:

```python
import os
os.makedirs("logs", exist_ok=True)
```

## Log Levels — When to Use Each

| Level | Method | When to Use |
|-------|--------|-------------|
| DEBUG | `logger.debug()` | Internal state, variable values, loop iterations |
| INFO | `logger.info()` | Normal flow milestones ("Login successful", "Browser started") |
| WARNING | `logger.warning()` | Unexpected but recoverable ("CAPTCHA detected", retry attempt) |
| ERROR | `logger.error()` | Operation failed but app continues |
| CRITICAL | `logger.critical()` | Application cannot continue |

## Migration: `print()` → `logging`

Replace all existing `print()` calls following this mapping:

| Old `print()` call | New logging call |
|---|---|
| `print("Starting portfolio copy...")` | `logger.info("Starting portfolio copy")` |
| `print(f"Entering email...")` | `logger.debug("Entering email into login form")` |
| `print("!! CAPTCHA DETECTED !!")` | `logger.warning("CAPTCHA detected — waiting for manual resolution")` |
| `print(f"Login process encountered an issue: {e}")` | `logger.error("Login process failed", exc_info=True)` |
| `print(f"Error acting on portfolio: {e}")` | `logger.error("Portfolio action failed", exc_info=True)` |

## Exception Logging

Always use `exc_info=True` when logging exceptions so the full traceback is recorded:

```python
try:
    await self.page.click("text=Continue with Google", timeout=2000)
except Exception:
    logger.warning("Could not click 'Continue with Google'", exc_info=True)
```

Avoid bare `except:` — always catch `Exception` at minimum:

```python
# Bad
try:
    ...
except:
    pass

# Good
try:
    ...
except Exception:
    logger.warning("Action failed, continuing", exc_info=True)
```

## Sensitive Data

**Never log credentials.** If referencing email or password:

```python
# Bad
logger.info(f"Logging in with email: {email}")

# Good
logger.info("Logging in with configured credentials")
```

## Log File Location

- Log file: `logs/sahelper.log`
- Add `logs/` to `.gitignore`
- Log rotation is optional for now; add `RotatingFileHandler` if file exceeds 10 MB

## Validation (Agent 3)

Test logging using `pytest`'s built-in `caplog` fixture:

```python
def test_login_logs_success(caplog):
    with caplog.at_level(logging.INFO):
        # trigger login logic (mocked)
        ...
    assert "Login successful" in caplog.text
```
