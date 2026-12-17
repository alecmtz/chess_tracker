from __future__ import annotations

import csv
import datetime as dt
import logging
import re
from pathlib import Path
from typing import TYPE_CHECKING

import gspread
import pandas as pd


import settings
from paths import BACKUP_DIR

if TYPE_CHECKING:
    import datasets as ds  # Only runs for type checkers, never at runtime

log = logging.getLogger(__name__)


class GoogleSheets:
    """Reads student IDs from the Student Information tab and writes result tabs."""
    def __init__(self):
        # Get access to google account
        self.gc = gspread.service_account(filename=settings.SERVICE_ACCOUNT_FILE)

        # Get the sheets
        self.spreadsheet = self.gc.open_by_key(settings.SPREADSHEET_ID)  # Fetch the main spreadsheet

    def get_student_ids(self, students: str) -> list:
        """Student IDs with blanks and duplicates removed (order kept)."""
        records = self.spreadsheet.worksheet(settings.STUDENT_WORKSHEET).get_all_records()
        ids = []
        for record in records:
            # Clean up columns -  we cast as str to make you numerical values come back as strings
            row = {str(key).lower().replace(" ", "_").replace("-", "_"): value for key, value in record.items()}
            student_id = row.get(students)
            if student_id not in ("", None):    # Checks whether a value is absent
                ids.append(student_id)

        # Check for duplicates
        unique = list(dict.fromkeys(ids))   # Cast to dict to remove duplicates, then convert back to a list
        length_unique = len(unique)
        length_ids = len(ids)

        if length_unique != length_ids:
            print(f"{length_ids - length_unique} duplicate student IDs removed.")
        return unique

    def write(self, df: pd.DataFrame, title: str, headers: list[str]) -> None:
        """Writes headers + rows to a new tab. If anything fails, saves a backup CSV instead."""
        rows = df.astype(object).where(df.notna(), "").values.tolist()
        l_rows = len(rows) + settings.SHEET_ROW_BUFFER
        l_headers = len(headers)
        try:
            worksheet = self._new_worksheet(title=title, rows=l_rows, cols=l_headers)
            worksheet.append_rows([headers, *rows])
            print(f"Data uploaded to tab '{worksheet.title}'")
        except Exception as e:
            log.exception("Upload to Google Sheets failed")
            backup_path = self._save_backup_csv(rows, headers, title)
            print(f"Upload failed: {e}\nYour data was saved to {backup_path}")

    def _new_worksheet(self, title: str, rows: int, cols: int) -> gspread.Worksheet:
        """Creates a tab named 'title', or 'title (1)', 'title (2)'... if it already exists. """
        # Collect every tab into a set comprehension
        existing = {ws.title for ws in self.spreadsheet.worksheets()}
        name, n = title, 1
        while name in existing:
            name = f"{title} ({n})"
            n += 1
        return self.spreadsheet.add_worksheet(title=name, rows=rows, cols=cols)

    @staticmethod
    def _save_backup_csv(rows: list, headers: list[str], title: str) -> Path:
        """ Writes rows to a timestamped CSV next to the script and returns its path. """
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        safe_title = re.sub(r"[^\w.-]+", "_", title)
        path = BACKUP_DIR / f"backup_{safe_title}_{dt.datetime.now():%Y-%m-%d_%H%M%S}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)
        log.info("Backup written to %s", path)
        return path
