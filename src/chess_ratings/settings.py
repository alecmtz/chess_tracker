""" Every tunable value in one place. Only the two machine-specific values come from .env. """

import os

from dotenv import load_dotenv

from paths import PROJECT_ROOT, SECRETS_DIR

load_dotenv(PROJECT_ROOT / ".env")

# ---- From .env ----
SPREADSHEET_ID = os.environ["SPREADSHEET_ID"]
SERVICE_ACCOUNT_FILE = SECRETS_DIR / os.environ["SERVICE_ACCOUNT_FILE"]

# ---- US Chess API ----
API_BASE_URL = "https://ratings-api.uschess.org/api/v1/"
RATING_TYPE = "Regular"
SECTIONS_PAGE_SIZE = 100    # endpoint maximum per request
OFFSET = 0
MAX_PAGES = 20              # safety cap: 2,000 sections per player
REQUEST_TIMEOUT = 10        # seconds
REQUEST_INTERVAL = 0.5      # polite pause before every request
MAX_ATTEMPTS = 5
BASE_DELAY = 5              # seconds before the first retry; doubles each time
MAX_DELAY = 120             # cap on any single wait

# ---- Pipeline ----
AGES = ["7andUnder", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18"]  # also: Under21, 50Plus, 65Plus
TOP_STUDENTS_MIN_YEAR = 2014
TOURNAMENTS_MIN_YEAR = 2014

# ---- Google Sheets ----
STUDENT_WORKSHEET = "Student Information"
US_STUDENT_NAME_COLUMN = "student_name"
US_STUDENT_ID_COLUMN = "us_student_id"    # header after lowercasing and replacing spaces with underscores
CAN_STUDENT_ID_COLUMN = "can_student_id"
SHEET_ROW_BUFFER = 10
