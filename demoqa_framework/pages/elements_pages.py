"""Page objects for the Elements module: Text Box, Check Box and Radio Button."""
from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class TextBoxPage(BasePage):
    """https://demoqa.com/text-box"""
    PATH = "/text-box"

    FULL_NAME = (By.ID, "userName")
    EMAIL = (By.ID, "userEmail")
    CURRENT_ADDRESS = (By.ID, "currentAddress")
    PERMANENT_ADDRESS = (By.ID, "permanentAddress")
    SUBMIT = (By.ID, "submit")
    OUTPUT = (By.ID, "output")
    # The output block re-uses the same ids as the inputs, so we scope them with #output
    OUT_NAME = (By.CSS_SELECTOR, "#output #name")
    OUT_EMAIL = (By.CSS_SELECTOR, "#output #email")
    OUT_CURRENT = (By.CSS_SELECTOR, "#output #currentAddress")
    OUT_PERMANENT = (By.CSS_SELECTOR, "#output #permanentAddress")

    def fill_form(self, name="", email="", current="", permanent=""):
        self.type(self.FULL_NAME, name)
        self.type(self.EMAIL, email)
        self.type(self.CURRENT_ADDRESS, current)
        self.type(self.PERMANENT_ADDRESS, permanent)
        return self

    def submit(self):
        self.click(self.SUBMIT)
        return self

    def is_output_displayed(self) -> bool:
        return self.is_present(self.OUTPUT)

    def email_has_error(self) -> bool:
        """DemoQA adds the CSS class 'field-error' to an invalid e-mail box."""
        return "field-error" in self.get_attribute(self.EMAIL, "class")

    @staticmethod
    def _value(text: str) -> str:
        """Output lines look like 'Name:John' or 'Current Address :Street' -> keep what follows the first colon."""
        return text.split(":", 1)[1].strip() if ":" in text else text.strip()

    def get_output(self) -> dict:
        """Return the displayed result as a dict containing only the fields that are shown."""
        result = {}
        for key, locator in (("name", self.OUT_NAME), ("email", self.OUT_EMAIL),
                             ("current", self.OUT_CURRENT), ("permanent", self.OUT_PERMANENT)):
            if self.is_present(locator, timeout=1):
                result[key] = self._value(self.get_text(locator))
        return result


class CheckBoxPage(BasePage):
    """https://demoqa.com/checkbox

    The page now renders an rc-tree widget: nodes are .rc-tree-treenode, the tickable
    control is .rc-tree-checkbox[aria-label="Select <Name>"] and collapsed/expanded
    branches are toggled through the .rc-tree-switcher spans (there are no
    "Expand all" / "Collapse all" buttons any more).
    """
    PATH = "/checkbox"

    OPEN_SWITCHERS = (By.CSS_SELECTOR, ".rc-tree-switcher_open")
    CLOSED_SWITCHERS = (By.CSS_SELECTOR, ".rc-tree-switcher_close")
    RESULT = (By.ID, "result")
    SELECTED_ITEMS = (By.CSS_SELECTOR, "#result .text-success")

    @staticmethod
    def _checkbox(label: str):
        return (By.CSS_SELECTOR, f'.rc-tree-checkbox[aria-label="Select {label}"]')

    @staticmethod
    def _node(label: str):
        return (By.XPATH,
                f'//div[contains(@class,"rc-tree-treenode")]'
                f'[.//span[contains(@class,"rc-tree-title") and normalize-space()="{label}"]]')

    def expand_all(self):
        """Open every collapsed branch (rc-tree expands one level per click, so repeat)."""
        for _ in range(50):
            closed = self.find_all(self.CLOSED_SWITCHERS)
            if not closed:
                break
            self.driver.execute_script("arguments[0].click();", closed[0])
        return self

    def collapse_all(self):
        """Close every open branch (collapsing the root hides all descendants)."""
        for _ in range(50):
            opened = self.find_all(self.OPEN_SWITCHERS)
            if not opened:
                break
            self.driver.execute_script("arguments[0].click();", opened[0])
        return self

    def toggle(self, node_id: str):
        """Tick / untick a node, e.g. 'home', 'desktop', 'documents', 'downloads'."""
        self.click(self._checkbox(node_id.title()))
        return self

    def is_node_visible(self, node_id: str) -> bool:
        return self.is_present(self._node(node_id.title()), timeout=2)

    def selected_items(self) -> list:
        """Return the lower-case names listed under 'You have selected :'."""
        return [e.text.strip().lower() for e in self.find_all(self.SELECTED_ITEMS)]

    def has_result(self) -> bool:
        return self.is_present(self.RESULT, timeout=2)


class RadioButtonPage(BasePage):
    """https://demoqa.com/radio-button"""
    PATH = "/radio-button"

    RESULT_TEXT = (By.CSS_SELECTOR, ".mt-3 .text-success")
    NO_RADIO = (By.ID, "noRadio")

    @staticmethod
    def _label(name: str):
        return (By.CSS_SELECTOR, f'label[for="{name}Radio"]')   # yesRadio / impressiveRadio

    def select(self, name: str):
        """name is 'yes' or 'impressive'."""
        self.click(self._label(name))
        return self

    def result(self) -> str:
        return self.get_text(self.RESULT_TEXT)

    def has_result(self) -> bool:
        return self.is_present(self.RESULT_TEXT, timeout=2)

    def is_no_enabled(self) -> bool:
        return self.driver.find_element(*self.NO_RADIO).is_enabled()
