"""
Module 1 - ELEMENTS (part 1): Text Box, Check Box, Radio Button.

Docstring convention (also used by the report generator):
    "TC-ID | Title"  then a line starting with "Expected:".
"""
import pytest
from selenium.common.exceptions import NoAlertPresentException

from pages.elements_pages import CheckBoxPage, RadioButtonPage, TextBoxPage
from utils.data_reader import read_csv

pytestmark = pytest.mark.elements


# ======================================================================= TEXT BOX
@pytest.mark.data_driven
@pytest.mark.parametrize("row", read_csv("text_box_data.csv"), ids=lambda r: r["case_id"])
def test_text_box_data_driven(driver, row):
    """TC-TB-01 | Submit the Text Box form with every row of text_box_data.csv (valid, invalid e-mail, empty).
    Expected: valid rows echo the data, invalid e-mail rows show a red e-mail box and no output, empty row shows no output.
    """
    page = TextBoxPage(driver).open_page()
    page.fill_form(row["full_name"], row["email"], row["current_address"], row["permanent_address"]).submit()

    if row["expected"] == "success":
        out = page.get_output()
        assert out.get("name") == row["full_name"]
        if row["email"]:
            assert out.get("email") == row["email"]
        else:
            assert "email" not in out
    elif row["expected"] == "email_error":
        assert page.email_has_error(), "invalid e-mail should be highlighted"
        assert not page.is_output_displayed(), "no output must be shown for an invalid e-mail"
    else:  # no_output
        assert not page.is_output_displayed()


@pytest.mark.negative
def test_text_box_empty_submit(driver):
    """TC-TB-02 | Click Submit with all fields empty.
    Expected: nothing is displayed in the output area.
    """
    page = TextBoxPage(driver).open_page().submit()
    assert not page.is_output_displayed()


def test_text_box_only_name(driver):
    """TC-TB-03 | Submit with the full name only (all other fields optional).
    Expected: output shows the name and no e-mail or address lines.
    """
    page = TextBoxPage(driver).open_page()
    page.fill_form(name="Only Name").submit()
    assert page.get_output() == {"name": "Only Name"}


@pytest.mark.negative
def test_text_box_invalid_email_highlighted(driver):
    """TC-TB-04 | Enter a name and an e-mail without '@' then submit.
    Expected: e-mail box gets the field-error style and no result is printed.
    """
    page = TextBoxPage(driver).open_page()
    page.fill_form(name="Valid Name", email="missing-at-sign.com").submit()
    assert page.email_has_error()
    assert not page.is_output_displayed()


@pytest.mark.negative
def test_text_box_long_input_edge_case(driver):
    """TC-TB-05 | Enter very long text (500 characters) in the name and address boxes.
    Expected: the application accepts it and echoes the name in the output.
    """
    long_text = "A" * 500
    page = TextBoxPage(driver).open_page()
    page.fill_form(name=long_text, current=long_text, permanent=long_text).submit()
    assert page.get_output().get("name") == long_text


@pytest.mark.negative
def test_text_box_script_injection_is_not_executed(driver):
    """TC-TB-06 | Enter an HTML script tag in the name box (basic XSS check).
    Expected: the text is shown literally and no JavaScript alert is raised.
    """
    payload = "<script>alert(1)</script>"
    page = TextBoxPage(driver).open_page()
    page.fill_form(name=payload).submit()
    assert page.get_output().get("name") == payload
    with pytest.raises(NoAlertPresentException):
        driver.switch_to.alert


# ======================================================================= CHECK BOX
def test_check_box_select_home_selects_all(driver):
    """TC-CB-01 | Expand the tree and tick the top-level Home node.
    Expected: Home and all its children are listed under 'You have selected'.
    """
    page = CheckBoxPage(driver).open_page().expand_all().toggle("home")
    items = page.selected_items()
    for name in ("home", "desktop", "documents", "downloads"):
        assert name in items


def test_check_box_select_single_child(driver):
    """TC-CB-02 | Tick only the Desktop node.
    Expected: desktop, notes and commands are selected; documents is not.
    """
    page = CheckBoxPage(driver).open_page().expand_all().toggle("desktop")
    items = page.selected_items()
    assert {"desktop", "notes", "commands"} <= set(items)
    assert "documents" not in items


@pytest.mark.negative
def test_check_box_nothing_selected_shows_no_result(driver):
    """TC-CB-03 | Open the page and select nothing.
    Expected: the 'You have selected' result block is not displayed.
    """
    page = CheckBoxPage(driver).open_page().expand_all()
    assert not page.has_result()


def test_check_box_untick_clears_result(driver):
    """TC-CB-04 | Tick Home and then untick it again.
    Expected: the result block disappears.
    """
    page = CheckBoxPage(driver).open_page().expand_all()
    page.toggle("home")
    assert page.has_result()
    page.toggle("home")
    assert not page.has_result()


def test_check_box_collapse_all_hides_children(driver):
    """TC-CB-05 | Expand all, then use Collapse all.
    Expected: child nodes (e.g. Desktop) are no longer visible.
    """
    page = CheckBoxPage(driver).open_page().expand_all()
    assert page.is_node_visible("desktop")
    page.collapse_all()
    assert not page.is_node_visible("desktop")


# ======================================================================= RADIO BUTTON
def test_radio_select_yes(driver):
    """TC-RB-01 | Select the Yes radio button.
    Expected: message 'You have selected Yes' (value shown: Yes).
    """
    assert RadioButtonPage(driver).open_page().select("yes").result() == "Yes"


def test_radio_select_impressive(driver):
    """TC-RB-02 | Select the Impressive radio button.
    Expected: value shown is Impressive.
    """
    assert RadioButtonPage(driver).open_page().select("impressive").result() == "Impressive"


def test_radio_switch_selection(driver):
    """TC-RB-03 | Select Yes and then switch to Impressive.
    Expected: the result is updated to the latest choice only.
    """
    page = RadioButtonPage(driver).open_page().select("yes").select("impressive")
    assert page.result() == "Impressive"


@pytest.mark.negative
def test_radio_no_option_is_disabled(driver):
    """TC-RB-04 | Inspect the No radio button.
    Expected: the No option is disabled and cannot be selected.
    """
    assert not RadioButtonPage(driver).open_page().is_no_enabled()


@pytest.mark.negative
def test_radio_no_selection_shows_no_message(driver):
    """TC-RB-05 | Open the page without choosing anything.
    Expected: no 'You have selected' message is shown.
    """
    assert not RadioButtonPage(driver).open_page().has_result()
