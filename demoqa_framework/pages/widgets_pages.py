"""Page objects for the Widgets module: Tabs, Accordian, Progress Bar and Slider."""
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.base_page import BasePage
from utils.config import SHORT_TIMEOUT, TIMEOUT


class TabsPage(BasePage):
    """https://demoqa.com/tabs"""
    PATH = "/tabs"

    @staticmethod
    def _tab(name):          # what / origin / use / more
        return (By.ID, f"demo-tab-{name}")

    @staticmethod
    def _pane(name):
        return (By.ID, f"demo-tabpane-{name}")

    def open_tab(self, name, timeout=TIMEOUT):
        self.click(self._tab(name), timeout=timeout)
        return self

    def is_active(self, name) -> bool:
        return self.get_attribute(self._tab(name), "aria-selected") == "true"

    def pane_text(self, name) -> str:
        return self.get_text(self._pane(name))

    def is_disabled(self, name) -> bool:
        return "disabled" in self.get_attribute(self._tab(name), "class")


class AccordianPage(BasePage):
    """https://demoqa.com/accordian  (DemoQA spells the path this way)

    DemoQA's React build no longer uses #sectionNHeading/#sectionNContent ids.
    Each item is now a .accordion-item with a .accordion-button (aria-expanded)
    and an .accordion-collapse that carries the 'show' class when open.
    """
    PATH = "/accordian"

    CONTAINER = "#accordianContainer"
    HEADINGS = (By.CSS_SELECTOR, CONTAINER + " .accordion-button")
    CONTENTS = (By.CSS_SELECTOR, CONTAINER + " .accordion-collapse")

    def _heading(self, n):
        return self.find_all(self.HEADINGS)[n - 1]      # n is 1-based, like the test names

    def _content(self, n):
        return self.find_all(self.CONTENTS)[n - 1]

    def toggle(self, n):
        """Click the heading of section n (a JS click avoids the CSS animation intercepting it)."""
        self.driver.execute_script("arguments[0].click();", self._heading(n))
        return self

    def is_expanded(self, n, expected=None, timeout=TIMEOUT) -> bool:
        """Return whether section n is open. If `expected` is given, wait for the CSS animation to reach it."""
        def opened(_):
            return self._heading(n).get_attribute("aria-expanded") == "true"
        if expected is not None:
            try:
                WebDriverWait(self.driver, timeout).until(lambda d: opened(d) == expected)
            except Exception:
                pass            # the assertion in the test reports the real failure
        return opened(None)

    def content_text(self, n) -> str:
        return self._content(n).text.strip()


class ProgressBarPage(BasePage):
    """https://demoqa.com/progress-bar"""
    PATH = "/progress-bar"

    START_STOP = (By.ID, "startStopButton")
    RESET = (By.ID, "resetButton")
    BAR = (By.CSS_SELECTOR, "#progressBar .progress-bar")

    def _bar(self):
        # Presence, not visibility: at 0% the bar has zero width, so Selenium calls it
        # "not visible" and a visibility wait would time out even though it is there.
        self.wait.until(EC.presence_of_element_located(self.BAR))
        return self.driver.find_element(*self.BAR)

    def value(self) -> int:
        return int(float(self._bar().get_attribute("aria-valuenow") or 0))

    def start_or_stop(self):
        self.click(self.START_STOP)
        return self

    def wait_until(self, target: int, timeout=40) -> int:
        WebDriverWait(self.driver, timeout).until(lambda d: self.value() >= target)
        return self.value()

    def reset(self):
        self.click(self.RESET)
        return self


class SliderPage(BasePage):
    """https://demoqa.com/slider"""
    PATH = "/slider"

    SLIDER = (By.CSS_SELECTOR, 'input[type="range"]')
    VALUE_BOX = (By.ID, "sliderValue")

    RIGHT, LEFT, HOME, END = Keys.ARROW_RIGHT, Keys.ARROW_LEFT, Keys.HOME, Keys.END

    def press(self, key, times=1):
        slider = self.find(self.SLIDER)
        for _ in range(times):
            slider.send_keys(key)
        return self

    def value(self) -> int:
        return int(self.get_attribute(self.VALUE_BOX, "value") or 0)
