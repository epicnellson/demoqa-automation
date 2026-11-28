"""
Shared pytest fixtures and hooks.

* `driver` fixture  : a fresh browser per test, so every test is independent.
* CLI options       : --browser, --headless, --screenshots
* report hook       : attaches a screenshot to the HTML report (always on failure,
                      on every test when --screenshots is given).
* report styling    : extra columns, dashboard summary and custom CSS are
                      provided by utils/report_hooks.py and assets/report.css.
"""
import os
from pathlib import Path

import pytest
from pytest_html import extras

from utils import report_hooks
from utils.driver_factory import get_driver
from utils.screenshot import take_screenshot


def pytest_addoption(parser):
    parser.addoption("--browser", default="chrome", help="chrome | firefox | edge")
    parser.addoption("--headless", action="store_true", help="run without opening a browser window")
    parser.addoption("--screenshots", action="store_true", help="capture a screenshot for PASSED tests too")


def pytest_configure(config):
    """Add project info to the 'Environment' table and load the custom CSS."""
    try:
        from pytest_metadata.plugin import metadata_key
        config.stash[metadata_key]["Project"] = report_hooks.PROJECT_NAME
        config.stash[metadata_key]["Browser"] = str(config.getoption("--browser")).capitalize()
        config.stash[metadata_key]["Group"] = report_hooks.GROUP_NAME
        config.stash[metadata_key]["Base URL"] = os.getenv("DEMOQA_URL", "https://demoqa.com")
        config.stash[metadata_key]["Selenium"] = report_hooks.selenium_version()
    except Exception:  # metadata plugin missing -> not critical
        pass

    css_path = Path(__file__).with_name("assets") / "report.css"
    if css_path.exists() and hasattr(config.option, "css"):
        absolute_css = str(css_path.resolve())
        if absolute_css not in config.option.css:
            config.option.css.append(absolute_css)


def pytest_sessionstart(session):
    report_hooks.pytest_sessionstart(session)


def pytest_html_report_title(report):
    report.title = report_hooks.report_title()


def pytest_html_results_table_header(cells):
    report_hooks.pytest_html_results_table_header(cells)


def pytest_html_results_table_row(report, cells):
    report_hooks.pytest_html_results_table_row(report, cells)


def pytest_html_results_summary(prefix, summary, postfix, session):
    report_hooks.pytest_html_results_summary(prefix, summary, postfix, session)


@pytest.fixture
def driver(request):
    """Open a browser before each test and always close it afterwards."""
    drv = get_driver(request.config.getoption("--browser"), request.config.getoption("--headless"))
    drv.implicitly_wait(0)          # we only use explicit waits (mixing both causes slow, flaky tests)
    yield drv
    drv.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """After each test body runs, capture a screenshot and attach it to the report."""
    outcome = yield
    report = outcome.get_result()
    report_hooks.attach_metadata(item, report)

    if report.when != "call":
        return
    drv = item.funcargs.get("driver")
    if drv is None:
        return
    failed = report.failed
    if failed or item.config.getoption("--screenshots"):
        try:
            take_screenshot(drv, item.name, "FAIL" if failed else "PASS")

            new_extras = []
            if failed:
                try:
                    page_url = drv.current_url
                except Exception:
                    page_url = None
                new_extras.append(extras.html(report_hooks.failure_banner(call.excinfo, page_url)))
                if page_url:
                    new_extras.append(extras.url(page_url, name="Open page"))

            new_extras.append(extras.png(drv.get_screenshot_as_base64(), name=item.name))
            report.extras = getattr(report, "extras", []) + new_extras
        except Exception:
            pass   # a dead browser must never hide the real test result
