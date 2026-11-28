"""Page objects for the Widgets module: Tabs, Accordian, Progress Bar and Slider."""
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait

from pages.base_page import BasePage
from utils.config import TIMEOUT


class TabsPage(BasePage):
    """https://demoqa.com/tabs"""
    PATH = "/tabs"

    @staticmethod
    def _tab(name):          # what / origin / use / more
        return (By.ID, f"demo-tab-{name}")

    @staticmethod
    def _pane(name):
        return (By.ID, f"demo-tabpane-{name}")

    def open_tab(self, name):
        self.click(self._tab(name))
        return self

    def is_active(self, name) -> bool:
        return self.get_attribute(self._tab(name), "aria-selected") == "true"

    def pane_text(self, name) -> str:
        return self.get_text(self._pane(name))

    def is_disabled(self, name) -> bool:
        return "disabled" in self.get_attribute(self._tab(name), "class")


class AccordianPage(BasePage):
    """https://demoqa.com/accordian  (DemoQA spells the path this way)"""
    PATH = "/accordian"

    @staticmethod
    def _heading(n):
        return (By.ID, f"section{n}Heading")

    @staticmethod
    def _content(n):
        return (By.ID, f"section{n}Content")

    def toggle(self, n):
        self.click(self._heading(n))
        return self

    def is_expanded(self, n, expected=None, timeout=TIMEOUT) -> bool:
        """Return whether section n is open. If `expected` is given, wait for the CSS animation to reach it."""
        def reached(_):
            classes = self.driver.find_element(*self._content(n)).get_attribute("class").split()
            is_open = "show" in classes and "collapsing" not in classes
            return is_open == expected
        if expected is not None:
            try:
                WebDriverWait(self.driver, timeout).until(reached)
            except Exception:
                pass            # the assertion in the test reports the real failure
        classes = self.driver.find_element(*self._content(n)).get_attribute("class").split()
        return "show" in classes

    def content_text(self, n) -> str:
        return self.get_text(self._content(n))


class ProgressBarPage(BasePage):
    """https://demoqa.com/progress-bar"""
    PATH = "/progress-bar"

    START_STOP = (By.ID, "startStopButton")
    RESET = (By.ID, "resetButton")
    BAR = (By.CSS_SELECTOR, "#progressBar .progress-bar")

    def value(self) -> int:
        return int(float(self.get_attribute(self.BAR, "aria-valuenow") or 0))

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
