"""
amazon_page.py
--------------
Page-Object Model (POM) for Amazon.com interactions shared across test cases.

Each public method represents one user-visible action or assertion,
keeping raw Selenium calls out of the test files themselves.
"""

import time
import logging
from typing import Optional

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException,
)

log = logging.getLogger(__name__)

# ── Timeouts ──────────────────────────────────────────────────────────────────
SHORT = 5
MEDIUM = 15
LONG = 30

# ── Candidate selectors for price, ordered by reliability ────────────────────
# Amazon frequently A/B-tests its DOM; having multiple fallbacks is essential.
PRICE_SELECTORS = [
    (By.CSS_SELECTOR, "span.a-price.aok-align-center span.a-offscreen"),  # detail page hero
    (By.CSS_SELECTOR, "#priceblock_ourprice"),
    (By.CSS_SELECTOR, "#priceblock_dealprice"),
    (By.CSS_SELECTOR, "span.a-price > span.a-offscreen"),
    (By.CSS_SELECTOR, "#apex_offerDisplay_desktop span.a-offscreen"),
    (By.CSS_SELECTOR, "#corePrice_feature_div span.a-offscreen"),
    (By.CSS_SELECTOR, "#price_inside_buybox"),
    (By.CSS_SELECTOR, ".a-price .a-offscreen"),
    (By.XPATH,        "//span[contains(@class,'a-price')]//span[@class='a-offscreen']"),
]

ADD_TO_CART_SELECTORS = [
    (By.ID,           "add-to-cart-button"),
    (By.CSS_SELECTOR, "#add-to-cart-button"),
    (By.CSS_SELECTOR, "input[name='submit.add-to-cart']"),
    (By.XPATH,        "//input[@id='add-to-cart-button']"),
    (By.XPATH,        "//button[contains(text(),'Add to Cart')]"),
]

CART_COUNT_SELECTORS = [
    (By.ID,           "nav-cart-count"),
    (By.CSS_SELECTOR, "#nav-cart-count"),
    (By.CSS_SELECTOR, "span#nav-cart-count"),
]


class AmazonPage:
    """Encapsulates all Selenium interactions with Amazon.com."""

    BASE_URL = "https://www.amazon.com"

    def __init__(self, driver: webdriver.Chrome):
        self.driver = driver
        self.wait = WebDriverWait(driver, MEDIUM)

    # ── Navigation ────────────────────────────────────────────────────────────

    def open(self) -> None:
        """Navigate to the Amazon homepage."""
        log.info("Opening %s", self.BASE_URL)
        self.driver.get(self.BASE_URL)
        self._dismiss_modal_if_present()

    # ── Search ────────────────────────────────────────────────────────────────

    def search(self, query: str) -> None:
        """Type *query* in the search box and submit."""
        log.info("Searching for: %s", query)
        search_box = self.wait.until(
            EC.element_to_be_clickable((By.ID, "twotabsearchtextbox"))
        )
        search_box.clear()
        search_box.send_keys(query)
        search_box.send_keys(Keys.RETURN)
        # Wait until at least one result card appears
        self.wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "div[data-component-type='s-search-result']")
            )
        )
        log.info("Search results loaded for: %s", query)

    # ── Product selection ─────────────────────────────────────────────────────

    def click_first_product(self) -> str:
        """
        Click the first non-sponsored search result and return its title.
        Falls back to the very first result if no organic result is found.
        """
        results = self.driver.find_elements(
            By.CSS_SELECTOR, "div[data-component-type='s-search-result']"
        )
        if not results:
            raise RuntimeError("No search results found on the page.")

        # Prefer the first result that is NOT labelled "Sponsored"
        chosen = None
        for r in results:
            text = r.text
            if "Sponsored" not in text and r.is_displayed():
                chosen = r
                break
        if chosen is None:
            chosen = results[0]

        # Grab the product title for logging
        try:
            title_el = chosen.find_element(By.CSS_SELECTOR, "span.a-text-normal")
            title = title_el.text.strip()
        except NoSuchElementException:
            title = "(title not found)"

        log.info("Clicking product: %s", title)

        # Click the title/image link
        link = chosen.find_element(By.CSS_SELECTOR, "a.a-link-normal.s-no-outline")
        self.driver.execute_script("arguments[0].click();", link)

        # Wait for the detail page to load
        self.wait.until(EC.presence_of_element_located((By.ID, "productTitle")))
        return self.driver.find_element(By.ID, "productTitle").text.strip()

    # ── Price extraction ──────────────────────────────────────────────────────

    def get_price(self) -> str:
        """
        Extract the product price from the detail page.
        Tries multiple selectors to handle Amazon's varied price UI.
        Returns the price string (e.g. '$999.00') or 'Price not found'.
        """
        for by, selector in PRICE_SELECTORS:
            try:
                elements = self.driver.find_elements(by, selector)
                for el in elements:
                    text = el.get_attribute("innerHTML").strip() or el.text.strip()
                    # Screen-reader spans have the price as text; visible spans may be empty
                    if text and "$" in text:
                        price = text.split("\n")[0].strip()
                        log.info("Price found via (%s, %s): %s", by, selector, price)
                        return price
            except Exception:
                continue

        # Last-resort: scan all elements containing '$'
        try:
            dollar_elements = self.driver.find_elements(
                By.XPATH, "//*[contains(text(),'$') and string-length(text())<20]"
            )
            for el in dollar_elements:
                text = el.text.strip()
                if text and "$" in text and any(c.isdigit() for c in text):
                    log.info("Price found via dollar scan: %s", text)
                    return text
        except Exception:
            pass

        log.warning("Price not found on page: %s", self.driver.current_url)
        return "Price not found"

    # ── Add to cart ───────────────────────────────────────────────────────────

    def add_to_cart(self) -> None:
        """Click the 'Add to Cart' button and confirm the item was added."""
        # Some products show a size/colour selector first — we skip those
        # by simply trying the button directly.
        btn = self._find_first(ADD_TO_CART_SELECTORS, timeout=MEDIUM)
        if btn is None:
            raise RuntimeError("'Add to Cart' button not found.")

        try:
            btn.click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click();", btn)

        log.info("'Add to Cart' clicked.")
        self._confirm_cart_action()

    # ── Cart verification ─────────────────────────────────────────────────────

    def get_cart_count(self) -> int:
        """Return the number shown on the cart icon (0 if unreadable)."""
        el = self._find_first(CART_COUNT_SELECTORS, timeout=SHORT)
        if el:
            try:
                return int(el.text.strip())
            except ValueError:
                pass
        return 0

    # ── Private helpers ───────────────────────────────────────────────────────

    def _find_first(self, selector_list, timeout: int = SHORT):
        """Return the first visible, enabled element matching any selector."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            for by, sel in selector_list:
                try:
                    el = self.driver.find_element(by, sel)
                    if el.is_displayed() and el.is_enabled():
                        return el
                except NoSuchElementException:
                    pass
            time.sleep(0.5)
        return None

    def _confirm_cart_action(self) -> None:
        """
        After clicking 'Add to Cart', Amazon may show:
          • A slide-in side panel ("Added to Cart")
          • A full confirmation page
          • A modal asking 'Go to Cart?' — we dismiss it
        We wait briefly for any of those signals.
        """
        confirmation_selectors = [
            (By.CSS_SELECTOR, "#NATC_SMART_WAGON_CONF_MSG_SUCCESS"),
            (By.CSS_SELECTOR, "#attachDisplayAddBaseAlert"),
            (By.CSS_SELECTOR, "h1.a-size-medium-plus"),  # "Added to Cart" page heading
            (By.CSS_SELECTOR, "#sw-atc-details-single-container"),
            (By.XPATH,        "//*[contains(text(),'Added to Cart')]"),
            (By.XPATH,        "//*[contains(text(),'added to Cart')]"),
        ]
        try:
            WebDriverWait(self.driver, MEDIUM).until(
                EC.any_of(*[EC.presence_of_element_located(s) for s in confirmation_selectors])
            )
            log.info("Cart confirmation received.")
        except TimeoutException:
            log.warning("Cart confirmation not detected; proceeding anyway.")

    def _dismiss_modal_if_present(self) -> None:
        """Close any location/sign-in modal that may block interaction."""
        try:
            close_btn = WebDriverWait(self.driver, SHORT).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "span.a-button-close"))
            )
            close_btn.click()
            log.info("Dismissed modal.")
        except TimeoutException:
            pass  # No modal — fine
