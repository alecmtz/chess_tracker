# chess_tracker

![CI](https://github.com/alecmtz/chess_tracker/actions/workflows/ci.yml/badge.svg)

Tracks US Chess results for students and uploads them to Google Sheets. Three reports are available:

| Menu option | What it does |
|---|---|
| `tournament` | Tournament results for each student, either the last N days (any number you choose) or one specific month (2014 onward) |
| `100` | Which of your students appear in the US Chess top 100 lists (ages 7 and under through 18) for a month |
| `member` | Each student's current Regular (R), Quick (Q) and Blitz (B) ratings, plus member details |
---

## Requirements

- Python 3.11+
- A Google service account JSON file
- Access to the target Google Spreadsheet (shared with the service account's email)

---

## Setup

### 1. Get the project files

**Option A — Download ZIP:**
1. Go to https://github.com/alecmtz/chess_tracker
2. Click the green **Code** button → **Download ZIP**
3. Locate the downloaded ZIP file and extract it

**Option B — Clone with Git:**
```bash
git clone https://github.com/alecmtz/chess_tracker.git
```

---

### 2. Open a terminal and navigate to the project folder

**Mac:**
1. Open **Terminal** (search for it in Spotlight with `Cmd + Space`)
2. Navigate to the project folder:

> Type `cd ` (with a space), then drag the folder into the Terminal window and press Enter.

**Windows:**
1. Open **Command Prompt** (search for `cmd` in the Start menu) or **PowerShell**
2. Navigate to the project folder:
```bash
cd C:\Users\YourName\Downloads\chess_tracker
```
> Replace `YourName` with your Windows username and adjust the path if you extracted it elsewhere.
> Tip: In File Explorer, hold `Shift` and right-click the project folder → **Open PowerShell window here** to open the terminal already in the right place.

---

### 3. Create a virtual environment

**Mac/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

#### How to tell if it worked

After running the activate command, look at the beginning of your terminal line.

**✅ Activated — you should see `(venv)` at the start:**

Mac:
```
(venv) yourname@Macbook chess_tracker %
```
Windows:
```
(venv) C:\Users\YourName\Downloads\chess_tracker>
```

**❌ Not activated — no `(venv)` prefix:**

Mac:
```
yourname@Macbook chess_tracker %
```
Windows:
```
C:\Users\YourName\Downloads\chess_tracker>
```

> ⚠️ If you don't see `(venv)`, do not continue. Re-run the activate command above before moving on. You must activate the virtual environment every time you open a new terminal window.

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

> ✅ You only need to do this **once**. The packages are saved inside the `venv` folder permanently. Do not delete the `venv` folder or you will need to repeat steps 3 and 4.

### 5. Add your service account file

Create a `secrets` folder in the root of the project and put your Google service account JSON file inside it:

```
chess_tracker/
├── secrets/
│   └── service_account.json   ← here
├── src/
│   └── chess_ratings/
│       └── main.py
└── requirements.txt
```

> ⚠️ Never commit `service_account.json` to GitHub. It is already listed in `.gitignore`.

### 6. Create your `.env` file

In the root of the project, create a file named `.env` with these two lines:

```
SPREADSHEET_ID=your-spreadsheet-id-here
SERVICE_ACCOUNT_FILE=service_account.json
```

- `SPREADSHEET_ID` is the long string in your sheet's URL: `docs.google.com/spreadsheets/d/`**`THIS_PART`**`/edit`
- `SERVICE_ACCOUNT_FILE` is just the file name. The program looks for it inside `secrets/`.

> 📁 The program creates a `data/` folder automatically the first time it runs. Progress files go in `data/raw/` and report CSVs go in `data/reports/`.

---

## Running the program

> ⚠️ The steps below must be repeated **every time** you want to run the program. You do not need to reinstall dependencies — just navigate, activate, and run.

**1. Open a terminal and navigate to the project folder** (see step 2 in Setup above)

**2. Activate the virtual environment**

Mac:
```bash
source venv/bin/activate
```
Windows:
```bash
venv\Scripts\activate
```

Make sure you see `(venv)` at the start of your terminal line before continuing.

**3. Run the program**

Mac:
```bash
python3 src/chess_ratings/main.py
```
Windows:
```bash
python src\chess_ratings\main.py
```

**4. Follow the prompts**

- Type `tournament` or `100` to choose a report, or `exit` to quit.
- `tournament` asks how many days back to look (1-15).
- `100` asks for a month in `YYYY-MM` format, or `current` for the most recent data available.

---

## What it does

1. Reads student US Chess IDs from the `Student Information` sheet in Google Sheets (blanks and duplicates are removed)
2. Fetches the selected data from the US Chess API
3. Filters the results (recent tournaments, or your students within the top 100 lists)
4. Creates a new dated worksheet tab (for example `tournament_2026-12-08, 16:30:00`) and uploads the results

**If something goes wrong partway:**
- Progress is saved to `data/raw/` as it goes. If the run is interrupted, run it again the same day with the same answers and it will resume instead of starting over.
- CSV copies of your reports are saved in `data/reports/`, including when the upload to Google Sheets fails.
- If the API rate-limits the program, it waits and retries automatically.

---

## Project structure

```
chess_tracker/
├── src/chess_ratings/
│   ├── main.py            # entry point and pipeline
│   ├── cli.py             # user prompts
│   ├── datasets.py        # definition of each report
│   ├── chess_api.py       # US Chess API client
│   ├── transform.py       # data cleaning and filtering
│   ├── google_sheets.py   # Google Sheets read/write
│   ├── raw_storage.py     # saves progress between runs
│   ├── settings.py        # all configurable values
│   └── paths.py
├── data/
│   ├── raw/               # saved API responses (progress files)
│   └── reports/           # report CSVs
├── tests/
├── requirements.txt
├── requirements-dev.txt
└── pyproject.toml
```

---

## Development

Install the development tools (pytest and ruff) and run the checks:

```bash
pip install -r requirements-dev.txt
python -m ruff check .
python -m pytest -v
```

The same checks run automatically on every pull request through GitHub Actions (`.github/workflows/ci.yml`).

---

## Troubleshooting

**`ModuleNotFoundError`** — Make sure your virtual environment is activated and you ran `pip install -r requirements.txt`.

**`KeyError: 'SPREADSHEET_ID'`** (or `SERVICE_ACCOUNT_FILE`) — Your `.env` file is missing, is not in the project root, or doesn't contain both lines.

**`FileNotFoundError` mentioning `service_account.json`** — Make sure the file is inside the `secrets/` folder and its name matches `SERVICE_ACCOUNT_FILE` in `.env`.

**`gspread.exceptions.APIError`** — Make sure the service account email has been granted access to the Google Spreadsheet.