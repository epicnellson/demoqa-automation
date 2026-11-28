"""Page object: Forms > Practice Form  (https://demoqa.com/automation-practice-form)"""
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from pages.base_page import SELECT_ALL, BasePage


class PracticeFormPage(BasePage):
    PATH = "/automation-practice-form"

    FIRST_NAME = (By.ID, "firstName")
    LAST_NAME = (By.ID, "lastName")
    EMAIL = (By.ID, "userEmail")
    MOBILE = (By.ID, "userNumber")
    DOB = (By.ID, "dateOfBirthInput")
    SUBJECTS = (By.ID, "subjectsInput")
    UPLOAD = (By.ID, "uploadPicture")
    ADDRESS = (By.ID, "currentAddress")
    STATE = (By.CSS_SELECTOR, "#state input")
    CITY = (By.CSS_SELECTOR, "#city input")
    SUBMIT = (By.ID, "submit")
    FORM = (By.ID, "userForm")
    MODAL_TITLE = (By.ID, "example-modal-sizes-title-lg")
    MODAL_ROWS = (By.CSS_SELECTOR, ".modal-body tbody tr")
    CLOSE_MODAL = (By.ID, "closeLargeModal")

    GENDER_IDS = {"Male": "gender-radio-1", "Female": "gender-radio-2", "Other": "gender-radio-3"}
    HOBBY_IDS = {"Sports": "hobbies-checkbox-1", "Reading": "hobbies-checkbox-2", "Music": "hobbies-checkbox-3"}

    # ---- filling the form
    def enter_name(self, first, last):
        self.type(self.FIRST_NAME, first)
        self.type(self.LAST_NAME, last)
        return self

    def enter_email(self, email):
        self.type(self.EMAIL, email)
        return self

    def select_gender(self, gender):
        """gender: Male / Female / Other. Any other value is ignored (used by the 'no gender' scenario)."""
        if gender in self.GENDER_IDS:
            self.click((By.CSS_SELECTOR, f'label[for="{self.GENDER_IDS[gender]}"]'))
        return self

    def enter_mobile(self, number):
        self.type(self.MOBILE, number)
        return self

    def enter_dob(self, text):
        """Type the date directly into the picker, for example 15 Mar 1995."""
        box = self.find(self.DOB)
        box.click()
        box.send_keys(SELECT_ALL, "a")
        box.send_keys(text, Keys.ENTER)
        return self

    def add_subject(self, subject):
        box = self.find(self.SUBJECTS)
        box.send_keys(subject)
        box.send_keys(Keys.ENTER)
        return self

    def select_hobby(self, hobby):
        self.click((By.CSS_SELECTOR, f'label[for="{self.HOBBY_IDS[hobby]}"]'))
        return self

    def upload_picture(self, path):
        self.driver.find_element(*self.UPLOAD).send_keys(str(path))
        return self

    def enter_address(self, address):
        self.type(self.ADDRESS, address)
        return self

    def select_state_city(self, state, city):
        """react-select drop-downs: type the value and press ENTER."""
        self.find(self.STATE).send_keys(state, Keys.ENTER)
        self.find(self.CITY).send_keys(city, Keys.ENTER)
        return self

    def submit(self):
        self.click(self.SUBMIT)
        return self

    def fill_mandatory(self, first, last, gender, mobile, email=""):
        """Convenience method that fills the fields DemoQA marks as required (plus optional e-mail)."""
        self.enter_name(first, last)
        if email:
            self.enter_email(email)
        self.select_gender(gender)
        self.enter_mobile(mobile)
        return self

    # ---- reading results
    def is_confirmation_displayed(self) -> bool:
        return self.is_present(self.MODAL_TITLE, timeout=4)

    def confirmation_title(self) -> str:
        return self.get_text(self.MODAL_TITLE)

    def confirmation_data(self) -> dict:
        """Return the submitted-data table as {label: value}."""
        data = {}
        for row in self.find_all(self.MODAL_ROWS):
            cells = row.find_elements(By.TAG_NAME, "td")
            if len(cells) == 2:
                data[cells[0].text.strip()] = cells[1].text.strip()
        return data

    def close_confirmation(self):
        self.click(self.CLOSE_MODAL)
        return self

    def is_form_invalid(self) -> bool:
        return self.is_field_invalid(self.FORM)

    def invalid_field_ids(self) -> list:
        """ids of all fields the browser currently marks as invalid."""
        return self.driver.execute_script(
            'return Array.from(document.querySelectorAll("#userForm input, #userForm textarea"))'
            ".filter(e => !e.checkValidity()).map(e => e.id);"
        )
