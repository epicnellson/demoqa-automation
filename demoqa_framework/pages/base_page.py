"""
BasePage - parent of every page object.

All Selenium calls (waits, clicks, typing) live here, so page classes and tests stay short,
and a change in the way we handle DemoQA quirks (ads, overlapping footer) is made in ONE place.
"""
import sys

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    ElementNotInteractableException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from utils.config import BASE_URL, SHORT_TIMEOUT, TIMEOUT

# Ctrl+A on Windows/Linux, Cmd+A on macOS
SELECT_ALL = Keys.COMMAND if sys.platform == "darwin" else Keys.CONTROL


class BasePage:
    PATH = "/"          # every page object overrides this with its own URL path

    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, TIMEOUT, ignored_exceptions=(StaleElementReferenceException,))

    # ------------------------------------------------------------------ navigation
    def open_page(self):
        """Open this page and remove the ad banners/footer that cover buttons on DemoQA."""
        self.driver.get(BASE_URL + self.PATH)
        self.remove_ads()
        return self

    def remove_ads(self):
        self.driver.execute_script(
            'document.querySelectorAll("#fixedban, footer, #adplus-anchor, iframe[id^=google_ads]")'
            ".forEach(e => e.remove());"
        )

    # ------------------------------------------------------------------ finders / waits
    def find(self, locator):
        """Wait until the element is visible and return it."""
        return self.wait.until(EC.visibility_of_element_located(locator))

    def find_all(self, locator):
        """Return all matching elements (empty list if none)."""
        return self.driver.find_elements(*locator)

    def is_present(self, locator, timeout=SHORT_TIMEOUT) -> bool:
        """True if the element becomes visible within `timeout` seconds (used for negative checks)."""
        try:
            WebDriverWait(self.driver, timeout).until(EC.visibility_of_element_located(locator))
            return True
        except TimeoutException:
            return False

    def wait_until_gone(self, locator, timeout=TIMEOUT) -> bool:
        """True if the element disappears (or is already absent) within `timeout` seconds."""
        try:
            WebDriverWait(self.driver, timeout).until(EC.invisibility_of_element_located(locator))
            return True
        except TimeoutException:
            return False

    # ------------------------------------------------------------------ actions
    def scroll_to(self, element):
        self.driver.execute_script('arguments[0].scrollIntoView({block: "center"});', element)

    def click(self, locator, timeout=TIMEOUT):
        """Click with a JavaScript fallback when an ad/overlay intercepts the click."""
        element = WebDriverWait(self.driver, timeout).until(EC.element_to_be_clickable(locator))
        self.scroll_to(element)
        try:
            element.click()
        except (ElementClickInterceptedException, ElementNotInteractableException):
            self.remove_ads()
            self.driver.execute_script("arguments[0].click();", self.find(locator))

    def type(self, locator, text, clear=True):
        """Clear the field (optional) and type `text`. An empty string just clears it."""
        element = self.find(locator)
        self.scroll_to(element)
        if clear:
            element.clear()
        if text:
            element.send_keys(text)

    def get_text(self, locator) -> str:
        return self.find(locator).text.strip()

    def get_attribute(self, locator, name) -> str:
        return self.find(locator).get_attribute(name) or ""

    def is_field_invalid(self, locator) -> bool:
        """Use the browser's HTML5 validation state (:invalid) to know whether a field/form was rejected."""
        element = self.driver.find_element(*locator)
        return bool(self.driver.execute_script("return !arguments[0].checkValidity();", element))
