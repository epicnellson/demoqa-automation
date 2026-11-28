"""Module 3 - WIDGETS: Tabs, Accordian, Progress Bar and Slider."""
import time

import pytest

from pages.widgets_pages import AccordianPage, ProgressBarPage, SliderPage, TabsPage
from utils.config import SHORT_TIMEOUT

pytestmark = pytest.mark.widgets


# ======================================================================= TABS
def test_tabs_default_tab_is_what(driver):
    """TC-TA-01 | Open the Tabs page.
    Expected: the 'What' tab is active and its text is displayed.
    """
    page = TabsPage(driver).open_page()
    assert page.is_active("what")
    assert "Lorem Ipsum" in page.pane_text("what")


@pytest.mark.parametrize("tab", ["origin", "use"])
def test_tabs_switch_between_tabs(driver, tab):
    """TC-TA-02 | Click the Origin tab and the Use tab (one run each).
    Expected: the clicked tab becomes active, the 'What' tab is deactivated and the new content is visible.
    """
    page = TabsPage(driver).open_page().open_tab(tab)
    assert page.is_active(tab)
    assert not page.is_active("what")
    assert page.pane_text(tab) != ""


@pytest.mark.negative
def test_tabs_disabled_tab_cannot_be_opened(driver):
    """TC-TA-03 | Try to click the disabled 'More' tab.
    Expected: the tab is marked disabled and the 'What' tab stays active.
    """
    page = TabsPage(driver).open_page()
    assert page.is_disabled("more")
    try:
        page.open_tab("more", timeout=SHORT_TIMEOUT)
    except Exception:
        pass                       # a disabled element may refuse the click - that is acceptable
    assert not page.is_active("more")
    assert page.is_active("what")


# ======================================================================= ACCORDIAN
def test_accordian_first_section_open_by_default(driver):
    """TC-AC-01 | Open the Accordian page.
    Expected: section 1 is expanded; sections 2 and 3 are collapsed.
    """
    page = AccordianPage(driver).open_page()
    assert page.is_expanded(1)
    assert not page.is_expanded(2)
    assert not page.is_expanded(3)


def test_accordian_open_second_section_closes_first(driver):
    """TC-AC-02 | Click the heading of section 2.
    Expected: section 2 opens and section 1 closes (only one section open at a time).
    """
    page = AccordianPage(driver).open_page().toggle(2)
    assert page.is_expanded(2, expected=True)
    assert not page.is_expanded(1, expected=False)
    assert "Lorem Ipsum" in page.content_text(2)


@pytest.mark.negative
def test_accordian_collapse_open_section(driver):
    """TC-AC-03 | Click the heading of the section that is already open.
    Expected: the section collapses and its text is hidden.
    """
    page = AccordianPage(driver).open_page().toggle(1)
    assert not page.is_expanded(1, expected=False)


# ======================================================================= PROGRESS BAR
def test_progress_bar_starts_at_zero(driver):
    """TC-PB-01 | Open the Progress Bar page.
    Expected: the bar shows 0%.
    """
    assert ProgressBarPage(driver).open_page().value() == 0


def test_progress_bar_start_and_stop(driver):
    """TC-PB-02 | Press Start, wait until the bar moves, press Stop.
    Expected: progress is greater than 0 and remains unchanged after stopping.
    """
    page = ProgressBarPage(driver).open_page().start_or_stop()
    page.wait_until(5)
    page.start_or_stop()                      # Stop
    stopped_at = page.value()
    time.sleep(2)
    assert 0 < stopped_at < 100
    assert page.value() == stopped_at


def test_progress_bar_reaches_100_and_resets(driver):
    """TC-PB-03 | Press Start and wait for the bar to reach 100%, then press Reset.
    Expected: the bar reaches 100% and Reset sets it back to 0%.
    """
    page = ProgressBarPage(driver).open_page().start_or_stop()
    assert page.wait_until(100) == 100
    page.reset()
    assert page.value() == 0


# ======================================================================= SLIDER
def test_slider_default_value(driver):
    """TC-SL-01 | Open the Slider page.
    Expected: the default value is 25.
    """
    assert SliderPage(driver).open_page().value() == 25


def test_slider_arrow_keys_change_value(driver):
    """TC-SL-02 | Press the Right arrow 5 times and then the Left arrow twice.
    Expected: the value box shows 28 (25 + 5 - 2).
    """
    page = SliderPage(driver).open_page()
    page.press(SliderPage.RIGHT, 5).press(SliderPage.LEFT, 2)
    assert page.value() == 28


@pytest.mark.negative
def test_slider_boundaries_are_enforced(driver):
    """TC-SL-03 | Move the slider to its maximum and press Right; then to its minimum and press Left.
    Expected: the value never goes above 100 or below 0.
    """
    page = SliderPage(driver).open_page()
    page.press(SliderPage.END).press(SliderPage.RIGHT)
    assert page.value() == 100
    page.press(SliderPage.HOME).press(SliderPage.LEFT)
    assert page.value() == 0
