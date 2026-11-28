"""Page object: Elements > Web Tables  (https://demoqa.com/webtables)"""
from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class WebTablesPage(BasePage):
    PATH = "/webtables"

    ADD_BUTTON = (By.ID, "addNewRecordButton")
    SEARCH = (By.ID, "searchBox")
    MODAL = (By.CSS_SELECTOR, ".modal-content")
    FIRST_NAME = (By.ID, "firstName")
    LAST_NAME = (By.ID, "lastName")
    EMAIL = (By.ID, "userEmail")
    AGE = (By.ID, "age")
    SALARY = (By.ID, "salary")
    DEPARTMENT = (By.ID, "department")
    SUBMIT = (By.ID, "submit")
    ROW_GROUPS = (By.CSS_SELECTOR, ".rt-tbody .rt-tr-group")

    # ---- reading the table
    def get_rows(self) -> list:
        """Return only rows that contain data (the grid pads itself with empty rows)."""
        rows = []
        for group in self.find_all(self.ROW_GROUPS):
            cells = [c.text.strip() for c in group.find_elements(By.CSS_SELECTOR, ".rt-td")]
            if any(cells[:6]):
                rows.append(cells[:6])      # first name, last name, age, email, salary, department
        return rows

    def row_count(self) -> int:
        return len(self.get_rows())

    # ---- add / edit / delete / search
    def open_add_form(self):
        self.click(self.ADD_BUTTON)
        self.find(self.MODAL)
        return self

    def fill_form(self, first="", last="", email="", age="", salary="", department=""):
        for locator, value in ((self.FIRST_NAME, first), (self.LAST_NAME, last), (self.EMAIL, email),
                               (self.AGE, age), (self.SALARY, salary), (self.DEPARTMENT, department)):
            self.type(locator, value)
        return self

    def submit(self):
        self.click(self.SUBMIT)
        return self

    def add_record(self, **data):
        self.open_add_form().fill_form(**data).submit()
        return self

    def is_form_open(self) -> bool:
        return self.is_present(self.MODAL, timeout=2)

    def wait_form_closed(self) -> bool:
        return self.wait_until_gone(self.MODAL, timeout=5)

    @staticmethod
    def _row_action(first_name: str, title: str):
        return (By.XPATH,
                f'//div[@class="rt-tr-group"][.//div[normalize-space()="{first_name}"]]//span[@title="{title}"]')

    def edit_row(self, first_name: str):
        self.click(self._row_action(first_name, "Edit"))
        self.find(self.MODAL)
        return self

    def delete_row(self, first_name: str):
        self.click(self._row_action(first_name, "Delete"))
        return self

    def search(self, text: str):
        self.type(self.SEARCH, text)
        return self
