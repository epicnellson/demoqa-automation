"""Page object: Elements > Web Tables  (https://demoqa.com/webtables)

The page is now a plain Bootstrap <table> (it used to be react-table with .rt-* classes):
data rows are tbody>tr, each with six <td> cells plus an action cell that holds
span[title="Edit"] / span[title="Delete"].
"""
import time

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
    ROWS = (By.CSS_SELECTOR, "tbody tr")
    CELLS = (By.TAG_NAME, "td")

    # ---- reading the table
    def get_rows(self) -> list:
        """Return the data rows as lists of the first six cells (name, surname, age, e-mail, salary, department)."""
        rows = []
        for tr in self.find_all(self.ROWS):
            cells = [c.text.strip() for c in tr.find_elements(*self.CELLS)]
            if len(cells) >= 6 and any(cells[:6]):
                rows.append(cells[:6])
        return rows

    def row_count(self) -> int:
        return len(self.get_rows())

    def _wait_rows_settle(self, timeout=3):
        """Wait until the table stops re-rendering (search filtering and delete are asynchronous)."""
        last = None
        deadline = time.time() + timeout
        while time.time() < deadline:
            current = tuple(tuple(r) for r in self.get_rows())
            if current == last:
                return
            last = current
            time.sleep(0.15)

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
    def _row(first_name: str):
        return (By.XPATH, f'//tbody/tr[td[1][normalize-space()="{first_name}"]]')

    def _click_row_action(self, first_name: str, title: str):
        row = self.find(self._row(first_name))
        action = row.find_element(By.CSS_SELECTOR, f'span[title="{title}"]')
        self.driver.execute_script("arguments[0].click();", action)

    def edit_row(self, first_name: str):
        self._click_row_action(first_name, "Edit")
        self.find(self.MODAL)
        return self

    def delete_row(self, first_name: str):
        self._click_row_action(first_name, "Delete")
        self.wait_until_gone(self._row(first_name), timeout=5)
        self._wait_rows_settle()
        return self

    def search(self, text: str):
        self.type(self.SEARCH, text)
        self._wait_rows_settle()
        return self
