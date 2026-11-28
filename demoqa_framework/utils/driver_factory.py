"""Creates WebDriver instances. Selenium 4.6+ downloads the driver automatically (Selenium Manager).

Why a persistent Chrome profile?
--------------------------------
demoqa.com serves a ~1.2 MB first-party bundle (index-*.js + index-*.css). From some
networks that download takes 20-60 s. A fresh browser per test starts with an empty
HTTP cache, so every test re-downloads it and the suite crawls (13 tests ~= 22 min).

Reusing one on-disk Chrome profile keeps the HTTP cache between browser launches:
the first test pays the download, the rest hit the cache (measured: 19 s -> 1.4 s).

Override the cache location with DEMOQA_PROFILE_DIR, or disable it with
DEMOQA_PROFILE_DIR=none.
"""
import os
import tempfile
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions

# Hard cap on driver.get(): a slow page can never block for Selenium's 120 s default.
PAGE_LOAD_TIMEOUT = int(os.getenv("DEMOQA_PAGE_LOAD_TIMEOUT", "45"))

# Persistent browser profile (and therefore persistent HTTP cache).
_PROJECT_DIR = Path(__file__).resolve().parents[1]
_profile_env = os.getenv("DEMOQA_PROFILE_DIR")
if _profile_env is not None and _profile_env.strip().lower() in ("", "none", "0", "off"):
    PROFILE_DIR = None
elif _profile_env:
    PROFILE_DIR = Path(_profile_env).expanduser().resolve()
else:
    PROFILE_DIR = _PROJECT_DIR / ".cache" / "chrome-profile"

# Ad/tracker hosts that make demoqa.com noisy and flaky. Blocked at the network
# layer (Chrome/Edge only) so the page settles faster and ads never cover elements.
BLOCKED_URLS = [
    "*googlesyndication.com*",
    "*doubleclick.net*",
    "*google-analytics.com*",
    "*googletagmanager.com*",
    "*adservice.google.com*",
    "*adsbygoogle*",
    "*amazon-adsystem.com*",
    "*taboola.com*",
    "*outbrain.com*",
    "*facebook.net*",
    "*scorecardresearch.com*",
    "*quantserve.com*",
    "*criteo.com*",
    "*pubmatic.com*",
    "*rubiconproject.com*",
]

# Chromium flags that remove background work and make startup/navigation faster.
CHROMIUM_ARGS = [
    "--window-size=1920,1080",
    "--disable-notifications",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-background-networking",
    "--disable-background-timer-throttling",
    "--disable-backgrounding-occluded-windows",
    "--disable-renderer-backgrounding",
    "--disable-sync",
    "--disable-default-apps",
    "--no-first-run",
    "--metrics-recording-only",
    "--disable-features=Translate,BackForwardCache,MediaRouter,OptimizationHints",
    "--disk-cache-size=268435456",
]


def _block_ads(driver):
    """Stop ad/tracker requests at the network layer (Chrome/Edge only)."""
    try:
        driver.execute_cdp_cmd("Network.enable", {})
        driver.execute_cdp_cmd("Network.setBlockedURLs", {"urls": BLOCKED_URLS})
    except Exception:
        pass


def _profile_args(profile_dir):
    if not profile_dir:
        return []
    try:
        profile_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        return []
    return ["--user-data-dir=" + str(profile_dir)]


def _start(build_options):
    """Start the browser, retrying once with a throwaway profile if the shared one is locked."""
    try:
        return build_options(PROFILE_DIR)
    except Exception:
        if PROFILE_DIR is None:
            raise
        # A leftover Chrome instance can hold the profile lock; fall back to a temp profile
        # so one bad run never breaks the suite (that test is just slower).
        fallback = Path(tempfile.mkdtemp(prefix="demoqa-profile-"))
        return build_options(fallback)


def get_driver(browser: str = "chrome", headless: bool = False):
    """Return a configured WebDriver for chrome, firefox or edge."""
    browser = browser.lower()

    if browser == "chrome":
        def build(profile_dir):
            opts = ChromeOptions()
            if headless:
                opts.add_argument("--headless=new")
            for arg in CHROMIUM_ARGS:
                opts.add_argument(arg)
            for arg in _profile_args(profile_dir):
                opts.add_argument(arg)
            opts.page_load_strategy = "normal"
            return webdriver.Chrome(options=opts)
    elif browser == "edge":
        def build(profile_dir):
            opts = EdgeOptions()
            if headless:
                opts.add_argument("--headless=new")
            for arg in CHROMIUM_ARGS:
                opts.add_argument(arg)
            for arg in _profile_args(profile_dir):
                opts.add_argument(arg)
            opts.page_load_strategy = "normal"
            return webdriver.Edge(options=opts)
    elif browser == "firefox":
        def build(profile_dir):
            opts = FirefoxOptions()
            if headless:
                opts.add_argument("-headless")
            if profile_dir:
                try:
                    profile_dir.mkdir(parents=True, exist_ok=True)
                    opts.add_argument("-profile", str(profile_dir))
                except OSError:
                    pass
            opts.page_load_strategy = "normal"
            return webdriver.Firefox(options=opts)
    else:
        raise ValueError(f"Unsupported browser: {browser}")

    driver = _start(build)

    # Never let one page load block for the client's 120 s default.
    driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)

    if browser in ("chrome", "edge"):
        _block_ads(driver)

    if not headless:
        driver.maximize_window()
    return driver
