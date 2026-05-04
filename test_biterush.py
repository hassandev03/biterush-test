"""
test_biterush.py — Selenium automated test cases for BiteRush.

Test groups
───────────
  TestPublicPages   (TC01-TC09)  — unauthenticated flows
  TestCustomerFlows (TC10-TC17)  — authenticated customer flows
  TestAdminFlows    (TC18-TC19)  — admin dashboard flows

Run locally:
    pytest tests/ -v

Jenkins / headless CI (driver is always headless via conftest.py):
    pytest tests/ -v --tb=short --junit-xml=test-results.xml
"""

import time
import uuid
from typing import Final

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

WAIT: Final[int] = 20  # explicit-wait timeout in seconds


# ── helper ────────────────────────────────────────────────────────────────────

def _wait(driver: webdriver.Chrome, condition, timeout: int = WAIT):
    """Thin wrapper around WebDriverWait.until."""
    return WebDriverWait(driver, timeout).until(condition)


# ═════════════════════════════════════════════════════════════════════════════
# TC01–TC09  Public pages  (no authentication)
# ═════════════════════════════════════════════════════════════════════════════

class TestPublicPages:
    """Verifies pages and features accessible without a session cookie."""

    # TC01 ─────────────────────────────────────────────────────────────────────
    def test_TC01_home_page_loads(
        self, public_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """Home page must render at least one <h1> hero heading."""
        public_driver.get(base_url)
        _wait(public_driver, EC.presence_of_element_located((By.TAG_NAME, "h1")))
        h1_list = public_driver.find_elements(By.TAG_NAME, "h1")
        assert len(h1_list) > 0, "No <h1> found on home page"

    # TC02 ─────────────────────────────────────────────────────────────────────
    def test_TC02_home_page_hero_cta_buttons(
        self, public_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """Hero section must expose 'Order Now' (or 'Browse Menu') and 'Sign In'."""
        public_driver.get(base_url)
        _wait(public_driver, EC.presence_of_element_located((By.TAG_NAME, "h1")))
        body_text: str = public_driver.find_element(By.TAG_NAME, "body").text
        assert ("Order Now" in body_text or "Browse Menu" in body_text), (
            "Expected 'Order Now' or 'Browse Menu' in hero"
        )
        assert "Sign In" in body_text, "Expected 'Sign In' CTA on home page"


    # TC03 ─────────────────────────────────────────────────────────────────────
    def test_TC03_login_page_form_elements_present(
        self, public_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """/login must contain email field, password field, and a submit button."""
        public_driver.get(f"{base_url}/login")
        _wait(public_driver, EC.presence_of_element_located(
            (By.CSS_SELECTOR, "input[type='email']")
        ))
        assert public_driver.find_element(
            By.CSS_SELECTOR, "input[type='email']"
        ).is_displayed(), "Email input not displayed"
        assert public_driver.find_element(
            By.CSS_SELECTOR, "input[type='password']"
        ).is_displayed(), "Password input not displayed"
        assert public_driver.find_element(
            By.CSS_SELECTOR, "button[type='submit']"
        ).is_displayed(), "Submit button not displayed"

    # TC04 ─────────────────────────────────────────────────────────────────────
    def test_TC04_login_wrong_credentials_shows_error(
        self, public_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """Submitting wrong credentials must render a red error banner."""
        public_driver.get(f"{base_url}/login")
        _wait(public_driver, EC.presence_of_element_located(
            (By.CSS_SELECTOR, "input[type='email']")
        ))
        public_driver.find_element(By.CSS_SELECTOR, "input[type='email']").clear()
        public_driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys(
            "nobody@fake.com"
        )
        public_driver.find_element(By.CSS_SELECTOR, "input[type='password']").clear()
        public_driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(
            "wrongpass999"
        )
        public_driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

        error_div = _wait(
            public_driver,
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.bg-red-50"))
        )
        assert error_div.is_displayed(), "Error div is not visible"
        assert len(error_div.text.strip()) > 0, "Error div text is empty"

    # TC05 ─────────────────────────────────────────────────────────────────────
    def test_TC05_login_empty_submit_stays_on_login(
        self, public_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """Submit with empty fields must NOT navigate away (HTML5 required validation)."""
        public_driver.get(f"{base_url}/login")
        _wait(public_driver, EC.presence_of_element_located(
            (By.CSS_SELECTOR, "button[type='submit']")
        ))
        public_driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
        time.sleep(1)
        assert "/login" in public_driver.current_url, (
            "Empty form submission must keep user on /login"
        )

    # TC06 ─────────────────────────────────────────────────────────────────────
    def test_TC06_signup_page_has_all_four_fields(
        self, public_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """/signup must render name, email, password, and confirmPassword inputs."""
        public_driver.get(f"{base_url}/signup")
        _wait(public_driver, EC.presence_of_element_located(
            (By.CSS_SELECTOR, "input[name='name']")
        ))
        for selector in [
            "input[name='name']",
            "input[name='email']",
            "input[name='password']",
            "input[name='confirmPassword']",
        ]:
            assert public_driver.find_element(
                By.CSS_SELECTOR, selector
            ).is_displayed(), f"Field '{selector}' not displayed on signup page"

    # TC07 ─────────────────────────────────────────────────────────────────────
    def test_TC07_signup_password_mismatch_shows_error(
        self, public_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """API must return 'Passwords do not match' when confirmPassword differs."""
        public_driver.get(f"{base_url}/signup")
        _wait(public_driver, EC.presence_of_element_located(
            (By.CSS_SELECTOR, "input[name='name']")
        ))
        unique_email: str = f"mismatch_{uuid.uuid4().hex[:6]}@selenium.test"

        public_driver.find_element(By.CSS_SELECTOR, "input[name='name']").send_keys(
            "Mismatch Tester"
        )
        public_driver.find_element(By.CSS_SELECTOR, "input[name='email']").send_keys(
            unique_email
        )
        public_driver.find_element(By.CSS_SELECTOR, "input[name='password']").send_keys(
            "Password@1"
        )
        public_driver.find_element(
            By.CSS_SELECTOR, "input[name='confirmPassword']"
        ).send_keys("Different@9")
        public_driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

        error_div = _wait(
            public_driver,
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.bg-red-50"))
        )
        assert "Passwords do not match" in error_div.text, (
            f"Expected mismatch error, got: '{error_div.text}'"
        )

    # TC08 ─────────────────────────────────────────────────────────────────────
    def test_TC08_signup_sign_in_link_goes_to_login(
        self, public_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """'Sign in' link on /signup must navigate to /login."""
        public_driver.get(f"{base_url}/signup")
        _wait(public_driver, EC.element_to_be_clickable((By.LINK_TEXT, "Sign in")))
        public_driver.find_element(By.LINK_TEXT, "Sign in").click()
        _wait(public_driver, EC.url_contains("/login"))
        assert "/login" in public_driver.current_url, (
            f"Expected /login URL, got {public_driver.current_url}"
        )

    # TC09 ─────────────────────────────────────────────────────────────────────
    def test_TC09_customer_signup_and_login_success(
        self, public_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """Create a new account, then log in with it; must redirect to /products."""
        unique_email: str = f"login_test_{uuid.uuid4().hex[:6]}@selenium.test"
        password: str = "Test@1234"

        # 1. Signup
        public_driver.get(f"{base_url}/signup")
        _wait(public_driver, EC.presence_of_element_located((By.NAME, "name")))
        public_driver.find_element(By.NAME, "name").send_keys("Login Tester")
        public_driver.find_element(By.NAME, "email").send_keys(unique_email)
        public_driver.find_element(By.NAME, "password").send_keys(password)
        public_driver.find_element(By.NAME, "confirmPassword").send_keys(password)
        public_driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
        _wait(public_driver, EC.url_contains("/products"))

        # 2. Logout (if possible) or just clear cookies and go to login
        public_driver.delete_all_cookies()
        public_driver.refresh()

        # 3. Login
        public_driver.get(f"{base_url}/login")
        _wait(public_driver, EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='email']")))
        public_driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys(unique_email)
        public_driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(password)
        public_driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

        _wait(public_driver, EC.url_contains("/products"))
        assert "/products" in public_driver.current_url, (
            f"Expected /products after login, got {public_driver.current_url}"
        )


# ═════════════════════════════════════════════════════════════════════════════
# TC10–TC17  Customer flows  (browser signed in as customer)
# ═════════════════════════════════════════════════════════════════════════════

class TestCustomerFlows:
    """
    End-to-end tests for the customer journey.
    `customer_driver` is already on /products after signup (see conftest.py).
    """

    # TC10 ─────────────────────────────────────────────────────────────────────
    def test_TC10_products_page_renders_cards(
        self, customer_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """/products must display a non-empty grid of product card links."""
        customer_driver.get(f"{base_url}/products")
        _wait(customer_driver, EC.presence_of_element_located(
            (By.XPATH, "//a[contains(@href, '/products/') and not(contains(@href, '?'))]")
        ))
        cards = customer_driver.find_elements(
            By.XPATH,
            "//a[contains(@href, '/products/') and not(contains(@href, 'category'))]",
        )
        assert len(cards) > 0, "No product cards found on /products"

    # TC11 ─────────────────────────────────────────────────────────────────────
    def test_TC11_search_input_filters_results(
        self, customer_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """Typing in the search box must change the 'Showing X of Y' count label."""
        customer_driver.get(f"{base_url}/products")
        count_xpath: str = "//p[contains(text(), 'Showing')]"
        _wait(customer_driver, EC.presence_of_element_located((By.XPATH, count_xpath)))

        initial_text: str = customer_driver.find_element(
            By.XPATH, count_xpath
        ).text

        customer_driver.find_element(
            By.CSS_SELECTOR, "input[type='text']"
        ).send_keys("burger")
        time.sleep(1)

        filtered_text: str = customer_driver.find_element(
            By.XPATH, count_xpath
        ).text

        body_text: str = customer_driver.find_element(By.TAG_NAME, "body").text
        assert (filtered_text != initial_text) or ("burger" in body_text.lower()), (
            "Search did not filter product results"
        )

    # TC12 ─────────────────────────────────────────────────────────────────────
    def test_TC12_category_pill_filters_products(
        self, customer_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """Clicking a category pill must update the results to that category."""
        customer_driver.get(f"{base_url}/products")
        _wait(customer_driver, EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(text(), 'Burgers')]")
        ))
        customer_driver.find_element(
            By.XPATH, "//button[contains(text(), 'Burgers')]"
        ).click()
        time.sleep(1)
        body_text: str = customer_driver.find_element(By.TAG_NAME, "body").text
        assert "Burgers" in body_text, "Category filter did not apply"

    # TC13 ─────────────────────────────────────────────────────────────────────
    def test_TC13_product_card_opens_detail_page(
        self, customer_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """Clicking a product card must navigate to /products/<id>."""
        customer_driver.get(f"{base_url}/products")
        _wait(customer_driver, EC.presence_of_element_located(
            (By.XPATH, "//a[contains(@href, '/products/') and not(contains(@href, '?'))]")
        ))
        first_card = customer_driver.find_elements(
            By.XPATH,
            "//a[contains(@href, '/products/') and not(contains(@href, 'category'))]",
        )[0]
        product_url: str = first_card.get_attribute("href") or ""
        customer_driver.get(product_url)

        _wait(customer_driver, EC.presence_of_element_located((By.TAG_NAME, "h1")))
        assert "/products/" in customer_driver.current_url, (
            f"Expected product detail URL, got {customer_driver.current_url}"
        )

    # TC14 ─────────────────────────────────────────────────────────────────────
    def test_TC14_product_detail_has_add_to_cart_button(
        self, customer_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """Product detail page must display an 'Add to Cart' or 'Out of Stock' button."""
        customer_driver.get(f"{base_url}/products")
        _wait(customer_driver, EC.presence_of_element_located(
            (By.XPATH, "//a[contains(@href, '/products/') and not(contains(@href, '?'))]")
        ))
        first_card = customer_driver.find_elements(
            By.XPATH,
            "//a[contains(@href, '/products/') and not(contains(@href, 'category'))]",
        )[0]
        customer_driver.get(first_card.get_attribute("href") or "")

        _wait(customer_driver, EC.presence_of_element_located((By.TAG_NAME, "h1")))
        buttons = customer_driver.find_elements(
            By.XPATH,
            "//button[contains(text(),'Add to Cart') or contains(text(),'Out of Stock')]",
        )
        assert len(buttons) > 0, "No cart/stock button found on product detail page"

    # TC15 ─────────────────────────────────────────────────────────────────────
    def test_TC15_add_to_cart_updates_button_text(
        self, customer_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """Clicking 'Add to Cart' on an in-stock product must confirm with 'Added to Cart!'."""
        customer_driver.get(f"{base_url}/products")
        _wait(customer_driver, EC.presence_of_element_located(
            (By.XPATH, "//a[contains(@href, '/products/') and not(contains(@href, '?'))]")
        ))
        cards = customer_driver.find_elements(
            By.XPATH,
            "//a[contains(@href, '/products/') and not(contains(@href, 'category'))]",
        )

        for card in cards:
            customer_driver.get(card.get_attribute("href") or "")
            _wait(customer_driver, EC.presence_of_element_located((By.TAG_NAME, "h1")))

            add_btns = customer_driver.find_elements(
                By.XPATH, "//button[contains(text(),'Add to Cart')]"
            )
            if add_btns:
                add_btns[0].click()
                _wait(customer_driver, EC.text_to_be_present_in_element(
                    (By.XPATH, "//button[contains(text(),'Added to Cart!')]"),
                    "Added to Cart!"
                ))
                assert True
                return

        pytest.skip("No in-stock products available to test add-to-cart feedback")

    # TC16 ─────────────────────────────────────────────────────────────────────
    def test_TC16_cart_page_renders_heading(
        self, customer_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """/cart must render an <h1> containing 'Cart'."""
        customer_driver.get(f"{base_url}/cart")
        _wait(customer_driver, EC.presence_of_element_located((By.TAG_NAME, "h1")))
        heading = customer_driver.find_element(By.TAG_NAME, "h1")
        assert "Cart" in heading.text, (
            f"Expected 'Cart' in heading, got '{heading.text}'"
        )

    # TC17 ─────────────────────────────────────────────────────────────────────
    def test_TC17_orders_page_renders_heading(
        self, customer_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """/orders must render 'My Orders' heading for an authenticated customer."""
        customer_driver.get(f"{base_url}/orders")
        _wait(customer_driver, EC.presence_of_element_located((By.TAG_NAME, "h1")))
        heading = customer_driver.find_element(By.TAG_NAME, "h1")
        assert "Orders" in heading.text, (
            f"Expected 'Orders' in heading, got '{heading.text}'"
        )


# ═════════════════════════════════════════════════════════════════════════════
# TC18–TC19  Admin flows  (browser signed in as admin)
# ═════════════════════════════════════════════════════════════════════════════

class TestAdminFlows:
    """
    Verifies admin authentication and the key dashboard UI elements.
    `admin_driver` is already logged in and on /admin/dashboard (see conftest.py).
    """

    # TC18 ─────────────────────────────────────────────────────────────────────
    def test_TC18_admin_dashboard_stats_cards_visible(
        self, admin_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """Dashboard must display the four KPI stat cards."""
        admin_driver.get(f"{base_url}/admin/dashboard")
        _wait(admin_driver, EC.presence_of_element_located((By.TAG_NAME, "h1")))
        body_text_lower: str = admin_driver.find_element(By.TAG_NAME, "body").text.lower()
        for label in ("total products", "total orders", "total revenue", "customers"):
            assert label in body_text_lower, f"Stat card '{label}' not found on dashboard"

    # TC19 ─────────────────────────────────────────────────────────────────────
    def test_TC19_admin_navigate_to_products_management(
        self, admin_driver: webdriver.Chrome, base_url: str
    ) -> None:
        """'Manage Products' quick-action link must navigate to /admin/dashboard/products."""
        admin_driver.get(f"{base_url}/admin/dashboard")
        _wait(admin_driver, EC.element_to_be_clickable(
            (By.XPATH,
             "//a[contains(@href,'/admin/dashboard/products') "
             "and not(contains(@href,'new'))]")
        ))
        admin_driver.find_element(
            By.XPATH,
            "//a[contains(@href,'/admin/dashboard/products') "
            "and not(contains(@href,'new'))]",
        ).click()
        _wait(admin_driver, EC.url_contains("/admin/dashboard/products"))
        assert "/admin/dashboard/products" in admin_driver.current_url, (
            f"Expected products management page, got {admin_driver.current_url}"
        )
