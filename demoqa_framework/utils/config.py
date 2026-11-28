"""Central configuration so URLs and timeouts are changed in one place."""
import os

BASE_URL = os.getenv("DEMOQA_URL", "https://demoqa.com")
TIMEOUT = int(os.getenv("DEMOQA_TIMEOUT", "15"))      # explicit-wait timeout (seconds)
SHORT_TIMEOUT = 3                                      # used when checking that something is ABSENT

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
REPORT_DIR = os.path.join(ROOT_DIR, "reports")
SCREENSHOT_DIR = os.path.join(REPORT_DIR, "screenshots")
