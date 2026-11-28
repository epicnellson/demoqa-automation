"""Screenshot helper used by the pytest hook in conftest.py."""
import os
import re
from datetime import datetime

from utils.config import SCREENSHOT_DIR


def take_screenshot(driver, test_name: str, status: str = "") -> str:
    """Save a PNG into reports/screenshots and return its path."""
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", test_name)[:80]
    stamp = datetime.now().strftime("%H%M%S")
    path = os.path.join(SCREENSHOT_DIR, f"{status}_{safe}_{stamp}.png")
    driver.save_screenshot(path)
    return path
