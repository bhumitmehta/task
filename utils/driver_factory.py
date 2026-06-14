"""
driver_factory.py
-----------------
Creates a configured Chrome WebDriver instance for each parallel worker.
Supports headless (CI/CD) and headed (local debug) modes via the
HEADLESS environment variable (default: headless=True).
"""

import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager


def create_driver(headless: bool | None = None) -> webdriver.Chrome:
    """
    Returns a Chrome WebDriver configured for Amazon test runs.

    Parameters
    ----------
    headless : bool | None
        True  → run headlessly (default / CI mode).
        False → open a visible browser window (local debug).
        None  → read from env var HEADLESS (truthy string = headless).
    """
    if headless is None:
        headless = os.getenv("HEADLESS", "true").lower() not in ("false", "0", "no")

    options = Options()

    if headless:
        options.add_argument("--headless=new")          # Chrome ≥ 112 headless mode

    # ── Stability / sandbox flags ──────────────────────────────────────────────
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")

    # ── Mimic a real desktop browser so Amazon doesn't block bot traffic ───────
    options.add_argument(
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )

    # ── Suppress automation detection flags ───────────────────────────────────
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--disable-blink-features=AutomationControlled")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.implicitly_wait(10)           # global implicit wait (seconds)
    driver.set_page_load_timeout(30)     # page-load timeout
    return driver
