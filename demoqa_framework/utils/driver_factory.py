"""Creates WebDriver instances. Selenium 4.6+ downloads the driver automatically (Selenium Manager)."""
from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions


def get_driver(browser: str = "chrome", headless: bool = False):
    """Return a configured WebDriver for chrome, firefox or edge."""
    browser = browser.lower()
    if browser == "chrome":
        opts = ChromeOptions()
        if headless:
            opts.add_argument("--headless=new")
        opts.add_argument("--window-size=1920,1080")
        opts.add_argument("--disable-notifications")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        # eager = do not wait for ad/tracker scripts; DemoQA loads faster and is less flaky
        opts.page_load_strategy = "eager"
        driver = webdriver.Chrome(options=opts)
    elif browser == "firefox":
        opts = FirefoxOptions()
        if headless:
            opts.add_argument("-headless")
        opts.page_load_strategy = "eager"
        driver = webdriver.Firefox(options=opts)
    elif browser == "edge":
        opts = EdgeOptions()
        if headless:
            opts.add_argument("--headless=new")
        opts.add_argument("--window-size=1920,1080")
        opts.page_load_strategy = "eager"
        driver = webdriver.Edge(options=opts)
    else:
        raise ValueError(f"Unsupported browser: {browser}")

    if not headless:
        driver.maximize_window()
    return driver
