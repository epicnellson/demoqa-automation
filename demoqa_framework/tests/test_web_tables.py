"""Module 1 - ELEMENTS (part 2): Web Tables (add, edit, delete, search, validation)."""
import pytest

from pages.web_tables_page import WebTablesPage

pytestmark = pytest.mark.elements

NEW_RECORD = dict(first="Test", last="Engineer", email="test.engineer@example.com",
                  age="30", salary="5000", department="QA")


def test_web_tables_default_records_are_loaded(driver):
    """TC-WT-01 | Open the Web Tables page.
    Expected: the three default records (Cierra, Alden, Kierra) are listed.
    """
    rows = WebTablesPage(driver).open_page().get_rows()
    assert len(rows) == 3
    assert [r[0] for r in rows] == ["Cierra", "Alden", "Kierra"]


def test_web_tables_add_valid_record(driver):
    """TC-WT-02 | Add a new record with valid data through the registration form.
    Expected: form closes and the table now contains 4 rows including the new record.
    """
    page = WebTablesPage(driver).open_page().add_record(**NEW_RECORD)
    assert page.wait_form_closed()
    rows = page.get_rows()
    assert len(rows) == 4
    assert ["Test", "Engineer", "30", "test.engineer@example.com", "5000", "QA"] in rows


@pytest.mark.negative
def test_web_tables_add_record_with_missing_fields(driver):
    """TC-WT-03 | Try to submit the registration form with every field empty.
    Expected: the form stays open and no record is added.
    """
    page = WebTablesPage(driver).open_page()
    before = page.row_count()
    page.open_add_form().submit()
    assert page.is_form_open()
    assert page.row_count() == before


@pytest.mark.negative
def test_web_tables_add_record_with_invalid_email(driver):
    """TC-WT-04 | Submit the form with an invalid e-mail (no '@').
    Expected: the form is rejected and the row count does not change.
    """
    page = WebTablesPage(driver).open_page()
    before = page.row_count()
    data = dict(NEW_RECORD, email="invalid-email")
    page.add_record(**data)
    assert page.is_form_open()
    assert page.row_count() == before


def test_web_tables_edit_record(driver):
    """TC-WT-05 | Edit the first name of the record 'Cierra' to 'Updated'.
    Expected: the table shows 'Updated' and no longer shows 'Cierra'.
    """
    page = WebTablesPage(driver).open_page().edit_row("Cierra")
    page.type(page.FIRST_NAME, "Updated")
    page.submit()
    assert page.wait_form_closed()
    names = [r[0] for r in page.get_rows()]
    assert "Updated" in names and "Cierra" not in names


def test_web_tables_delete_record(driver):
    """TC-WT-06 | Delete the record 'Alden'.
    Expected: the row is removed and 2 rows remain.
    """
    page = WebTablesPage(driver).open_page().delete_row("Alden")
    names = [r[0] for r in page.get_rows()]
    assert "Alden" not in names
    assert len(names) == 2


def test_web_tables_search_existing_record(driver):
    """TC-WT-07 | Search for 'Cierra' in the search box.
    Expected: exactly one row (Cierra) is displayed.
    """
    rows = WebTablesPage(driver).open_page().search("Cierra").get_rows()
    assert len(rows) == 1 and rows[0][0] == "Cierra"


@pytest.mark.negative
def test_web_tables_search_no_match(driver):
    """TC-WT-08 | Search for text that does not exist ('zzzz').
    Expected: no data rows are displayed.
    """
    assert WebTablesPage(driver).open_page().search("zzzz").row_count() == 0
