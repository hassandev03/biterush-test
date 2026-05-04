"""
conftest.py — shared fixtures for BiteRush Selenium test suite.

Three driver scopes are provided:
  - public_driver   : fresh browser, NOT logged in  (module scope)
  - customer_driver : browser that registered + logged in as customer (module scope)
  - admin_driver    : browser logged in as admin  (module scope)

Each fixture creates one Chrome instance per test module and tears it down
after the module finishes, so the suite runs efficiently in CI.
"""

import time
import uuid
from typing import Generator

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# ── Constants ────────────────────────────────────────────────────────────────

BASE_URL: str = "http://localhost:3001"
ADMIN_EMAIL: str = "admin@biterush.pk"
ADMIN_PASSWORD: str = "Admin@123"
IMPLICIT_WAIT: int = 10
EXPLICIT_WAIT: int = 15


# ── Internal helpers ─────────────────────────────────────────────────────────

def _make_headless_driver() -> webdriver.Chrome:
    """Return a configured headless Chrome WebDriver instance."""
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-setuid-sandbox")
    return webdriver.Chrome(options=options)


def _do_login(driver: webdriver.Chrome, email: str, password: str) -> None:
    """Navigate to /login, fill credentials, and submit.

    Waits until the URL is no longer /login, confirming a successful redirect.
    """
    driver.get(f"{BASE_URL}/login")
    w = WebDriverWait(driver, EXPLICIT_WAIT)
    w.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='email']")))

    driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys(email)
    driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(password)
    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

    w.until(EC.url_changes(f"{BASE_URL}/login"))


# ── Session fixture ───────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def base_url() -> str:
    """Return the application base URL used by all tests."""
    return BASE_URL


# ── Public driver (no auth) ───────────────────────────────────────────────────

@pytest.fixture(scope="module")
def public_driver() -> Generator[webdriver.Chrome, None, None]:
    """Headless Chrome with NO authenticated session."""
    driver = _make_headless_driver()
    driver.implicitly_wait(IMPLICIT_WAIT)
    yield driver
    driver.quit()


# ── Customer driver (registers + logs in once) ────────────────────────────────

@pytest.fixture(scope="module")
def customer_driver(base_url: str) -> Generator[webdriver.Chrome, None, None]:
    """Headless Chrome pre-authenticated as a fresh customer account.

    A unique email is generated each run via uuid4 to avoid duplicate-email
    errors across repeated pipeline executions against the same DB.
    """
    driver = _make_headless_driver()
    driver.implicitly_wait(IMPLICIT_WAIT)
    w = WebDriverWait(driver, EXPLICIT_WAIT)

    unique_email: str = f"testuser_{uuid.uuid4().hex[:8]}@selenium.test"

    driver.get(f"{base_url}/signup")
    w.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[name='name']")))

    driver.find_element(By.CSS_SELECTOR, "input[name='name']").send_keys("Selenium Tester")
    driver.find_element(By.CSS_SELECTOR, "input[name='email']").send_keys(unique_email)
    driver.find_element(By.CSS_SELECTOR, "input[name='password']").send_keys("Test@1234")
    driver.find_element(By.CSS_SELECTOR, "input[name='confirmPassword']").send_keys("Test@1234")
    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

    # After successful signup, Next.js redirects to /products
    w.until(EC.url_contains("/products"))

    yield driver
    driver.quit()


# ── Admin driver (logs in once) ───────────────────────────────────────────────

@pytest.fixture(scope="module")
def admin_driver(base_url: str) -> Generator[webdriver.Chrome, None, None]:
    """Headless Chrome pre-authenticated as the seeded admin account."""
    driver = _make_headless_driver()
    driver.implicitly_wait(IMPLICIT_WAIT)

    _do_login(driver, ADMIN_EMAIL, ADMIN_PASSWORD)

    yield driver
    driver.quit()
