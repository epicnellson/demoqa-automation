"""Presentation layer for the pytest-html report.

The hooks in this module do not touch the tests.  They only read the test
docstrings and markers that already exist and turn them into a presentation
friendly report:

* extra result columns: TC ID, Module, Type, Description, Expected Result
* a dashboard style summary with pass rate, duration and per-module numbers
* a title that contains the presenting group (``GROUP_NAME`` env var)
* a concise failure banner shown before the screenshot / traceback

The hooks are imported by ``conftest.py`` so pytest registers them.
"""
from __future__ import annotations

import os
import platform
import re
import time
from datetime import datetime
from html import escape
from pathlib import Path

import pytest

GROUP_NAME = os.getenv("GROUP_NAME", "Group")
PROJECT_NAME = "DemoQA Selenium Automation"

# test file stem -> readable module name
MODULE_LABELS = {
    "test_elements_basic": "Elements",
    "test_web_tables": "Web Tables",
    "test_practice_form": "Forms",
    "test_widgets": "Widgets",
}

TYPE_CLASSES = {
    "Positive": "qa-badge--pos",
    "Negative": "qa-badge--neg",
    "Data-Driven": "qa-badge--data",
}

_suite_started = time.time()


# --------------------------------------------------------------------------- #
# session helpers
# --------------------------------------------------------------------------- #
def pytest_sessionstart(session):
    """Remember when the run started so the summary can show total duration."""
    global _suite_started
    _suite_started = time.time()


def report_title() -> str:
    return f"{GROUP_NAME} - {PROJECT_NAME} Test Report"


def selenium_version() -> str:
    try:
        import selenium

        return getattr(selenium, "__version__", "unknown")
    except Exception:
        return "unknown"


# --------------------------------------------------------------------------- #
# test metadata
# --------------------------------------------------------------------------- #
def parse_docstring(doc: str | None) -> tuple[str, str, str]:
    """Split ``"TC-ID | Title"`` + ``"Expected: ..."`` into three strings."""
    if not doc:
        return "", "", ""

    lines = [line.strip() for line in doc.strip().splitlines() if line.strip()]
    if not lines:
        return "", "", ""

    tc_id = ""
    description = ""
    expected = ""

    first = lines[0]
    if "|" in first:
        tc_id, description = (part.strip() for part in first.split("|", 1))
    else:
        description = first

    for line in lines[1:]:
        if line.lower().startswith("expected:"):
            expected = line.split(":", 1)[1].strip()
            break

    return tc_id, description, expected


def module_label(nodeid: str) -> str:
    stem = Path(str(nodeid).split("::")[0]).stem
    fallback = stem.replace("test_", "").replace("_", " ").title().strip()
    return MODULE_LABELS.get(stem, fallback or "Other")


def classify_type(keywords) -> str:
    keywords = keywords or {}
    if "negative" in keywords:
        return "Negative"
    if "data_driven" in keywords:
        return "Data-Driven"
    return "Positive"


def attach_metadata(item, report) -> None:
    """Attach TC ID / description / expected text to a pytest report object."""
    doc = getattr(getattr(item, "function", None), "__doc__", None)
    if not doc:
        doc = getattr(getattr(item, "obj", None), "__doc__", None)

    tc_id, description, expected = parse_docstring(doc)
    report._tc_meta = {
        "tc_id": tc_id,
        "module": module_label(report.nodeid),
        "type": classify_type(getattr(report, "keywords", None)),
        "description": description,
        "expected": expected,
    }


def failure_banner(excinfo, url: str | None = None) -> str:
    """A compact red banner with the exception type, message and page URL."""
    exc_type = "Error"
    message = ""
    if excinfo is not None:
        exc_type = getattr(getattr(excinfo, "type", None), "__name__", "Error")
        message = str(getattr(excinfo, "value", "")).strip()

    if len(message) > 1200:
        message = message[:1200] + "..."

    parts = [
        '<div class="qa-failure">',
        '<div class="qa-failure__title"><span class="qa-dot qa-dot--fail"></span>Test failed</div>',
        f'<div class="qa-failure__type">{escape(exc_type)}</div>',
    ]
    if message:
        parts.append(f'<div class="qa-failure__msg">{escape(message)}</div>')
    if url:
        safe_url = escape(url, quote=True)
        parts.append(
            '<div class="qa-failure__url">Page: '
            f'<a href="{safe_url}" target="_blank" rel="noreferrer">{escape(url)}</a>'
            "</div>"
        )
    parts.append("</div>")
    return "".join(parts)


# --------------------------------------------------------------------------- #
# results table hooks
# --------------------------------------------------------------------------- #
def pytest_html_results_table_header(cells):
    cells[:] = [
        '<th class="sortable col-result-th" data-column-type="result">Result</th>',
        '<th class="sortable col-tcid-th" data-column-type="tcid">TC ID</th>',
        '<th class="col-module-th">Module</th>',
        '<th class="col-type-th">Type</th>',
        '<th class="col-desc-th">Description</th>',
        '<th class="col-expected-th">Expected Result</th>',
        '<th class="sortable col-testid-th" data-column-type="testId">Test</th>',
        '<th class="sortable col-duration-th" data-column-type="duration">Duration</th>',
        '<th class="col-links-th">Links</th>',
    ]


_TEST_CELL_RE = re.compile(r'<td class="col-testId">(.*?)</td>', re.S)


def pytest_html_results_table_row(report, cells):
    meta = getattr(report, "_tc_meta", None) or {}

    result_cell = cells[0] if len(cells) > 0 else '<td class="col-result"></td>'
    duration_cell = cells[2] if len(cells) > 2 else '<td class="col-duration"></td>'
    links_cell = cells[3] if len(cells) > 3 else '<td class="col-links"></td>'

    default_test_cell = cells[1] if len(cells) > 1 else ""
    match = _TEST_CELL_RE.search(default_test_cell)
    raw_name = match.group(1) if match else escape(report.nodeid)
    # Drop the long "tests/test_xxx.py::" prefix but keep "::setup"/"::teardown".
    short_name = raw_name.split("::", 1)[1] if "::" in raw_name else raw_name
    short_name = short_name.replace("_", "_<wbr>")

    tc_id = escape(meta.get("tc_id") or "-")
    module = escape(meta.get("module") or "")
    type_name = meta.get("type") or "Positive"
    type_class = TYPE_CLASSES.get(type_name, "qa-badge--pos")
    description = escape(meta.get("description") or "")
    expected = escape(meta.get("expected") or "")

    cells[:] = [
        result_cell,
        f'<td class="col-tcid">{tc_id}</td>',
        f'<td class="col-module">{module}</td>',
        f'<td class="col-type"><span class="qa-badge {type_class}">{escape(type_name)}</span></td>',
        f'<td class="col-desc">{description}</td>',
        f'<td class="col-expected">{expected}</td>',
        f'<td class="col-testId">{short_name}</td>',
        duration_cell,
        links_cell,
    ]


# --------------------------------------------------------------------------- #
# summary hook
# --------------------------------------------------------------------------- #
def pytest_html_results_summary(prefix, summary, postfix, session):
    prefix.append(build_summary(session))


def _metadata(session) -> dict:
    try:
        from pytest_metadata.plugin import metadata_key

        return dict(session.config.stash[metadata_key])
    except Exception:
        return {}


def _report_data(session):
    plugin_manager = session.config.pluginmanager
    plugin = plugin_manager.getplugin("html")
    if plugin is not None and hasattr(plugin, "_report"):
        return plugin._report

    # The report plugin can be registered under a generated name; find it by
    # its private report object instead of relying on the plugin name.
    for candidate in plugin_manager.get_plugins():
        if hasattr(candidate, "_report") and hasattr(candidate, "_generate_report"):
            return candidate._report
    return None


def _terminal_stats(session):
    reporter = session.config.pluginmanager.getplugin("terminalreporter")
    return getattr(reporter, "stats", None)


def _outcome_counts(report_data) -> dict:
    counts = {
        "passed": 0,
        "failed": 0,
        "skipped": 0,
        "error": 0,
        "xfailed": 0,
        "xpassed": 0,
    }
    if report_data is not None:
        for key, value in report_data.outcomes.items():
            if key in counts:
                counts[key] = value.get("value", 0)
    return counts


def _counts_from_stats(stats) -> dict:
    counts = {
        "passed": 0,
        "failed": 0,
        "skipped": 0,
        "error": 0,
        "xfailed": 0,
        "xpassed": 0,
    }
    for key in counts:
        counts[key] = len(stats.get(key, []) or [])
    return counts


def _module_breakdown_from_stats(stats) -> dict:
    severity = {"passed": 0, "skipped": 1, "failed": 2}
    categories = [
        ("passed", "passed"),
        ("failed", "failed"),
        ("error", "failed"),
        ("skipped", "skipped"),
        ("xfailed", "skipped"),
        ("xpassed", "failed"),
    ]

    per_test = {}
    for category, outcome in categories:
        for report in stats.get(category, []) or []:
            nodeid = getattr(report, "nodeid", None)
            if not nodeid:
                continue
            current = per_test.setdefault(
                nodeid, {"module": module_label(nodeid), "outcome": outcome}
            )
            if severity[outcome] > severity[current["outcome"]]:
                current["outcome"] = outcome

    rows = {}
    for info in per_test.values():
        bucket = rows.setdefault(info["module"], {"passed": 0, "failed": 0, "skipped": 0})
        bucket[info["outcome"]] += 1

    return dict(sorted(rows.items(), key=lambda item: item[0].lower()))


_RESULT_CELL_RE = re.compile(r'<td class="col-result">(.*?)</td>', re.S)


def _worst_outcome(entries) -> str:
    labels = set()
    for entry in entries or []:
        for cell in entry.get("resultsTableRow", []) or []:
            match = _RESULT_CELL_RE.search(cell)
            if match:
                labels.add(match.group(1).strip().lower())

    if labels & {"failed", "error", "xpassed"}:
        return "failed"
    if labels & {"skipped", "xfailed"}:
        return "skipped"
    return "passed"


def _module_breakdown(report_data) -> dict:
    rows = {}
    if report_data is None:
        return rows

    tests = (report_data.data or {}).get("tests", {})
    for nodeid, entries in tests.items():
        module = module_label(nodeid)
        bucket = rows.setdefault(module, {"passed": 0, "failed": 0, "skipped": 0})
        bucket[_worst_outcome(entries)] += 1

    return dict(sorted(rows.items(), key=lambda item: item[0].lower()))


def _format_duration(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    if seconds < 1:
        return f"{seconds * 1000:.0f} ms"
    if seconds < 60:
        return f"{seconds:.1f} s"

    minutes, sec = divmod(int(round(seconds)), 60)
    if minutes < 60:
        return f"{minutes}m {sec:02d}s"

    hours, minutes = divmod(minutes, 60)
    return f"{hours}h {minutes:02d}m {sec:02d}s"


def _svg_bar(counts: dict) -> str:
    segments = [
        (counts.get("passed", 0), "#16a34a"),
        (counts.get("failed", 0), "#dc2626"),
        (counts.get("error", 0), "#991b1b"),
        (counts.get("skipped", 0) + counts.get("xfailed", 0), "#f59e0b"),
        (counts.get("xpassed", 0), "#7c3aed"),
    ]
    total = sum(value for value, _ in segments) or 1

    x = 0.0
    rects = []
    for value, color in segments:
        if not value:
            continue
        width = value / total * 100
        rects.append(
            f'<rect x="{x:.3f}" y="0" width="{width:.3f}" height="12" fill="{color}"></rect>'
        )
        x += width

    return (
        '<svg class="qa-bar" viewBox="0 0 100 12" preserveAspectRatio="none" '
        'role="img" aria-label="Test outcome distribution">'
        + "".join(rects)
        + "</svg>"
    )


def _legend(counts: dict) -> str:
    items = [
        ("Passed", counts.get("passed", 0), "#16a34a"),
        ("Failed", counts.get("failed", 0), "#dc2626"),
        ("Errors", counts.get("error", 0), "#991b1b"),
        ("Skipped", counts.get("skipped", 0) + counts.get("xfailed", 0), "#f59e0b"),
    ]
    return "".join(
        f'<span><span class="qa-dot" style="background:{color}"></span>'
        f"{label} <b>{value}</b></span>"
        for label, value, color in items
    )


def build_summary(session) -> str:
    config = session.config
    meta = _metadata(session)
    report_data = _report_data(session)
    stats = _terminal_stats(session)
    if stats:
        counts = _counts_from_stats(stats)
        modules = _module_breakdown_from_stats(stats)
    else:
        counts = _outcome_counts(report_data)
        modules = _module_breakdown(report_data)

    passed = counts["passed"]
    failed = counts["failed"]
    errors = counts["error"]
    skipped = counts["skipped"] + counts["xfailed"]
    xpassed = counts["xpassed"]
    total = passed + failed + errors + skipped + xpassed
    executed = passed + failed + errors + xpassed
    rate = (passed / executed * 100) if executed else 0.0

    browser = str(config.getoption("--browser", default="chrome")).capitalize()
    headless = bool(config.getoption("--headless", default=False))
    browser_text = f"{browser} (headless)" if headless else browser

    project = meta.get("Project") or PROJECT_NAME
    platform_text = meta.get("Platform") or platform.platform()
    python_text = meta.get("Python") or platform.python_version()
    selenium_text = meta.get("Selenium") or selenium_version()
    pytest_text = meta.get("pytest") or pytest.__version__
    base_url = meta.get("Base URL") or os.getenv("DEMOQA_URL", "https://demoqa.com")
    generated = datetime.now().strftime("%d %b %Y, %H:%M:%S")
    duration_text = _format_duration(time.time() - _suite_started)

    module_rows = []
    for name, row in modules.items():
        module_rows.append(
            "<tr>"
            f"<td>{escape(name)}</td>"
            f'<td class="num pass">{row["passed"]}</td>'
            f'<td class="num fail">{row["failed"]}</td>'
            f'<td class="num skip">{row["skipped"]}</td>'
            f'<td class="num">{row["passed"] + row["failed"] + row["skipped"]}</td>'
            "</tr>"
        )
    if not module_rows:
        module_rows.append('<tr><td colspan="5">No test results recorded.</td></tr>')

    return f"""
<div class="qa-summary">
  <div class="qa-summary__head">
    <div>
      <p class="qa-summary__group">{escape(GROUP_NAME)}</p>
      <p class="qa-summary__project">{escape(project)}</p>
    </div>
    <div class="qa-summary__stamp">
      <span>Generated</span>
      <strong>{escape(generated)}</strong>
    </div>
  </div>

  <div class="qa-meta">
    <div class="qa-meta__item"><span>Browser</span><strong>{escape(browser_text)}</strong></div>
    <div class="qa-meta__item"><span>Platform</span><strong>{escape(platform_text)}</strong></div>
    <div class="qa-meta__item"><span>Python</span><strong>{escape(python_text)}</strong></div>
    <div class="qa-meta__item"><span>Selenium</span><strong>{escape(selenium_text)}</strong></div>
    <div class="qa-meta__item"><span>pytest</span><strong>{escape(pytest_text)}</strong></div>
    <div class="qa-meta__item"><span>Base URL</span><strong>{escape(base_url)}</strong></div>
  </div>

  <div class="qa-kpis">
    <div class="qa-kpi qa-kpi--pass"><span>Pass rate</span><strong>{rate:.1f}%</strong></div>
    <div class="qa-kpi"><span>Passed</span><strong>{passed}</strong></div>
    <div class="qa-kpi qa-kpi--fail"><span>Failed</span><strong>{failed + errors}</strong></div>
    <div class="qa-kpi qa-kpi--skip"><span>Skipped</span><strong>{skipped}</strong></div>
    <div class="qa-kpi"><span>Total</span><strong>{total}</strong></div>
    <div class="qa-kpi"><span>Duration</span><strong class="qa-kpi__duration">{escape(duration_text)}</strong></div>
  </div>

  <div class="qa-bar-wrap">
    {_svg_bar(counts)}
    <div class="qa-bar-legend">{_legend(counts)}</div>
  </div>

  <div>
    <h3 class="qa-subtitle">Results by module</h3>
    <table class="qa-modules">
      <thead>
        <tr><th>Module</th><th class="num">Passed</th><th class="num">Failed</th><th class="num">Skipped</th><th class="num">Total</th></tr>
      </thead>
      <tbody>{''.join(module_rows)}</tbody>
    </table>
  </div>
</div>
"""
