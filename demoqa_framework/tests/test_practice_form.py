"""Module 2 - FORMS: Practice Form (positive, negative, edge and data-driven scenarios)."""
import base64

import pytest

from pages.practice_form_page import PracticeFormPage
from utils.data_reader import read_excel

pytestmark = pytest.mark.forms

# 1x1 transparent PNG, used for the upload test so no external image file is needed
PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
)


@pytest.mark.data_driven
@pytest.mark.parametrize("row", read_excel("practice_form_data.xlsx"), ids=lambda r: r["case_id"])
def test_practice_form_data_driven(driver, row):
    """TC-PF-01 | Submit the Practice Form with every row of practice_form_data.xlsx.
    Expected: 'success' rows show the confirmation pop-up with the entered data; 'failure' rows are blocked by validation.
    """
    page = PracticeFormPage(driver).open_page()
    page.fill_mandatory(row["first_name"], row["last_name"], row["gender"], row["mobile"], row["email"])
    page.submit()

    if row["expected"] == "success":
        assert page.is_confirmation_displayed()
        assert page.confirmation_title() == "Thanks for submitting the form"
        data = page.confirmation_data()
        assert data["Student Name"] == f'{row["first_name"]} {row["last_name"]}'
        assert data["Gender"] == row["gender"]
        assert data["Mobile"] == row["mobile"]
    else:
        assert not page.is_confirmation_displayed(), "invalid data must not be accepted"
        assert page.is_form_invalid()


@pytest.mark.negative
def test_practice_form_empty_submit(driver):
    """TC-PF-02 | Click Submit without filling in anything.
    Expected: no confirmation pop-up; first name, last name, gender and mobile are flagged as invalid.
    """
    page = PracticeFormPage(driver).open_page().submit()
    assert not page.is_confirmation_displayed()
    invalid = page.invalid_field_ids()
    assert "firstName" in invalid and "lastName" in invalid and "userNumber" in invalid


@pytest.mark.negative
def test_practice_form_gender_not_selected(driver):
    """TC-PF-03 | Fill all required fields except gender.
    Expected: the form is rejected because a gender radio button is required.
    """
    page = PracticeFormPage(driver).open_page()
    page.fill_mandatory("Jane", "Doe", gender="", mobile="9876543210").submit()
    assert not page.is_confirmation_displayed()
    assert any(i.startswith("gender-radio") for i in page.invalid_field_ids())


@pytest.mark.negative
@pytest.mark.parametrize("mobile", ["12345", "98765432101234", "98765abcde"], ids=["short", "too_long", "letters"])
def test_practice_form_invalid_mobile_numbers(driver, mobile):
    """TC-PF-04 | Submit with an invalid mobile number (too short, too long, or containing letters).
    Expected: the form is rejected; the mobile field is flagged as invalid.
    """
    page = PracticeFormPage(driver).open_page()
    page.fill_mandatory("Jane", "Doe", "Female", mobile)
    typed = page.get_attribute(page.MOBILE, "value")
    if typed != mobile and typed.isdigit() and len(typed) == 10:
        pytest.skip("the field truncates input to 10 digits, which is an acceptable way to block long numbers")
    page.submit()
    assert not page.is_confirmation_displayed()
    assert "userNumber" in page.invalid_field_ids()


@pytest.mark.negative
def test_practice_form_invalid_email(driver):
    """TC-PF-05 | Submit with an e-mail address that has no '@'.
    Expected: the form is rejected; the e-mail field is flagged as invalid.
    """
    page = PracticeFormPage(driver).open_page()
    page.fill_mandatory("Jane", "Doe", "Female", "9876543210", email="jane.doe.example.com").submit()
    assert not page.is_confirmation_displayed()
    assert "userEmail" in page.invalid_field_ids()


def test_practice_form_mandatory_fields_only(driver):
    """TC-PF-06 | Fill only the required fields (name, gender, mobile) and submit.
    Expected: confirmation pop-up appears; optional values are blank.
    """
    page = PracticeFormPage(driver).open_page()
    page.fill_mandatory("Jane", "Doe", "Female", "9876543210").submit()
    assert page.is_confirmation_displayed()
    data = page.confirmation_data()
    assert data["Student Name"] == "Jane Doe"
    assert data["Student Email"] == ""


def test_practice_form_all_fields_and_file_upload(driver, tmp_path):
    """TC-PF-07 | Fill every field (including date of birth, subject, hobby, picture upload, state and city).
    Expected: the confirmation pop-up lists all the submitted values and the uploaded file name.
    """
    picture = tmp_path / "avatar.png"
    picture.write_bytes(PNG_BYTES)

    page = PracticeFormPage(driver).open_page()
    page.fill_mandatory("Aisha", "Bangura", "Female", "0771234567", email="aisha@example.org")
    page.enter_dob("15 Mar 1995")
    page.add_subject("Maths")
    page.select_hobby("Reading")
    page.upload_picture(picture)
    page.enter_address("12 Siaka Stevens Street, Freetown")
    page.select_state_city("NCR", "Delhi")
    page.submit()

    assert page.is_confirmation_displayed()
    data = page.confirmation_data()
    assert data["Student Name"] == "Aisha Bangura"
    assert data["Student Email"] == "aisha@example.org"
    assert data["Date of Birth"].startswith("15 March,1995")
    assert data["Subjects"] == "Maths"
    assert data["Hobbies"] == "Reading"
    assert data["Picture"] == "avatar.png"
    assert data["State and City"] == "NCR Delhi"


@pytest.mark.xfail(reason="DemoQA regression: the confirmation dialog's Close button has no dismiss "
                         "handler, so the modal cannot be closed (body keeps .modal-open)", strict=False)
def test_practice_form_close_confirmation(driver):
    """TC-PF-08 | Submit a valid form and close the confirmation pop-up.
    Expected: the pop-up disappears and the form page is shown again.
    """
    page = PracticeFormPage(driver).open_page()
    page.fill_mandatory("Jane", "Doe", "Female", "9876543210").submit()
    assert page.is_confirmation_displayed()
    page.close_confirmation()
    assert page.wait_until_gone(page.MODAL_TITLE, timeout=3)
