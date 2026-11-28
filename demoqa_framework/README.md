# DemoQA Selenium Automation Framework (Python + pytest)

Automated UI tests for https://demoqa.com using **Selenium WebDriver**, **pytest** and the **Page Object Model**.

| Module | Pages covered | Test file |
|---|---|---|
| Elements | Text Box, Check Box, Radio Button, Web Tables | `tests/test_elements_basic.py`, `tests/test_web_tables.py` |
| Forms | Practice Form | `tests/test_practice_form.py` |
| Widgets | Tabs, Accordian, Progress Bar, Slider | `tests/test_widgets.py` |

Data-driven testing: `data/text_box_data.csv` (CSV) and `data/practice_form_data.xlsx` (Excel).

## Setup
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows      (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```
Google Chrome (or Firefox / Edge) must be installed. Selenium 4.6+ downloads the driver automatically.

## Run
```bash
pytest                                   # everything, Chrome, HTML report in reports/report.html
pytest --screenshots                     # also capture a screenshot for PASSED tests (for the report)
pytest --headless                        # no browser window
pytest --browser firefox
pytest -m elements                       # one module   (elements | forms | widgets)
pytest -m negative                       # only negative / edge-case tests
pytest -m data_driven                    # only CSV/Excel driven tests
pytest tests/test_widgets.py -k slider   # a single group
```
Outputs: `reports/report.html` (self-contained) and PNG files in `reports/screenshots/`.

## Structure
```
conftest.py          driver fixture, CLI options, screenshot-to-report hook
pytest.ini           markers and default options (HTML report)
pages/               Page Objects (base_page.py holds waits, safe click, ad removal)
tests/               test cases - no locators here, only page-object calls and assertions
data/                CSV / Excel test data
utils/               config, driver factory, data readers, screenshot helper
reports/             generated HTML report and screenshots
```

## Notes on DemoQA
* Ads and the footer can cover buttons; `BasePage.remove_ads()` removes them and `click()` falls back to a JavaScript click.
* Every test opens its own browser, so tests are independent and can run in any order.
* Each test docstring starts with a test-case ID (`TC-XX-NN`) and an `Expected:` line, which matches the project report.
* The site is a public demo and can change; if a locator breaks, fix it once in the matching page object.
