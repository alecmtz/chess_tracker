import gspread
import csv
import datetime as dt
import pandas as pd

from paths import SECRETS_DIR, DATA_DIR
from pathlib import Path
from gspread.exceptions import WorksheetNotFound


class GoogleSheets:
    """
    Handles all interactions with the chess tracker Google Spreadsheet.

    Manages reading student data from the Student Information sheet
    and writing tournament results to dated worksheet tabs.
    """

    SPREADSHEET_ID = "1PuM3GgFI9z6B0_WU3itMjzDcihk5C1KaT1i0CXIXI7E"
    SERVICE_ACCOUNT = SECRETS_DIR / "service_account_susan.json"
    STUDENT_WORKSHEET = "Student Information"
    TOURNAMENT_COLUMN_TITLES = [
        "Student Id",
        "Tournament End Date",
        "Tournament State",
        "Event",
        "Section",
        "Rating System",
        "Pre-Rating",
        "Post-Rating"
    ]
    TOURNAMENT_NUM_COLUMNS = len(TOURNAMENT_COLUMN_TITLES)
    TOP_100_COLUMN_TITLES = [
        "Position",
        "Student Id",
        "Rating",
        "State",
        "Age",
        "Report Date"
    ]
    TOP_100_NUM_COLUMNS = len(TOP_100_COLUMN_TITLES)

    def __init__(self):
        """
        Authenticates with Google Sheets via a service account and loads
        the main spreadsheet and student worksheet.
        """
        # Get access to google account
        self.gc = gspread.service_account(filename=GoogleSheets.SERVICE_ACCOUNT)

        # Get the sheets
        self.spreadsheet = self.gc.open_by_key(GoogleSheets.SPREADSHEET_ID)  # Fetch the main spreadsheet
        self.student_sheet = self.spreadsheet.worksheet(GoogleSheets.STUDENT_WORKSHEET)  # Fetch the student worksheet

        # Get today's date
        self.today = dt.date.today()

    def load_tournament_data(self, df: pd.DataFrame) -> None:
        rows = []
        try:
            # Copy df then convert df to list
            df = df.copy()
            rows = df.astype(object).where(df.notna(), "").values.tolist()

            tournament_sheet = self.create_new_tournament_sheet(rows_of_data=rows)
            tournament_sheet.append_rows(rows)
            print("Data was uploaded successfully")
        except Exception as e:
            backup_path = self._save_backup_csv(rows, dataset="tournament")
            print(f"Upload failed: {e}")
            print(f"Your data was saved to {backup_path}")

    def load_top_player_sheet(self, df: pd.DataFrame) -> None:
        rows = []
        try:
            # Copy df then convert df to list
            df = df.copy()
            rows = df.astype(object).where(df.notna(), "").values.tolist()

            tournament_sheet = self.create_new_top_player_sheet(rows_of_data=rows)
            tournament_sheet.append_rows(rows)
            print("Data was uploaded successfully")
        except Exception as e:
            backup_path = self._save_backup_csv(rows, dataset="top_100")
            print(f"Upload failed: {e}")
            print(f"Your data was saved to {backup_path}")

    def create_new_tournament_sheet(self, rows_of_data: list) -> gspread.Worksheet:
        """
        Creates a new worksheet titled with today's date and adds column headers.

        If a sheet for today already exists, creates a duplicate titled
        '{date} (1)' and warns the user.

        Args:
            rows_of_data: List of rows used to calculate the required sheet size.

        Returns:
            The newly created gspread Worksheet object.
        """
        len_data = len(rows_of_data) + 10  # Added 10 for extra buffering

        try:
            # Check if worksheet already exists
            self.spreadsheet.worksheet(f"{self.today}")
        except WorksheetNotFound:
            # Create a new worksheet with today's date
            tournament_sheet = self.spreadsheet.add_worksheet(title=f"{self.today}", rows=len_data,
                                                              cols=GoogleSheets.TOURNAMENT_NUM_COLUMNS)
            print(f"New sheet has been created with today's date: {self.today}")
        else:
            # Create duplicate with today's date
            print(f"Warning: A sheet for {self.today} already exists. Creating duplicate '{self.today} (1)'. If you"
                  f" run it again today it will skip the Google Sheets upload and save the data to a backup CSV :)")
            tournament_sheet = self.spreadsheet.add_worksheet(title=f"{self.today} (1)", rows=len_data,
                                                              cols=GoogleSheets.TOURNAMENT_NUM_COLUMNS)
        tournament_sheet.append_row(GoogleSheets.TOURNAMENT_COLUMN_TITLES)

        return tournament_sheet

    def create_new_top_player_sheet(self, rows_of_data: list) -> gspread.Worksheet:

        len_data = len(rows_of_data) + 10  # Added 10 for extra buffering

        try:
            # Check if worksheet already exists
            self.spreadsheet.worksheet(f"top-100 {self.today}")
        except WorksheetNotFound:
            # Create a new worksheet with today's date
            tournament_sheet = self.spreadsheet.add_worksheet(title=f"top-100 {self.today}", rows=len_data,
                                                              cols=GoogleSheets.TOP_100_NUM_COLUMNS)
            print(f"New sheet has been created with today's date: {self.today}")
        else:
            # Create duplicate with today's date
            print(f"Warning: A sheet for {self.today} already exists. Creating duplicate '{self.today} (1)'. If you"
                  f" run it again today it will skip the Google Sheets upload and save the data to a backup CSV :)")
            tournament_sheet = self.spreadsheet.add_worksheet(title=f"{self.today} (1)", rows=len_data,
                                                              cols=GoogleSheets.TOP_100_NUM_COLUMNS)
        tournament_sheet.append_row(GoogleSheets.TOP_100_COLUMN_TITLES)

        return tournament_sheet

    def get_student_spreadsheet(self) -> pd.DataFrame:
        """ Returns the Student Information worksheet as a cleaned pandas DataFrame """
        return self._convert_to_df(self.student_sheet)

    def get_students(self) -> pd.DataFrame:
        """ Returns a list of all student US Chess IDs from the Student Information sheet """
        # return self.get_student_spreadsheet().get("student_id").to_list()
        return self.get_student_spreadsheet()

    @staticmethod
    def _convert_to_df(datasheet) -> pd.DataFrame:
        """
        Converts a gspread worksheet into a pandas DataFrame with cleaned column names.
        Column names are lowercased and spaces/hyphens replaced with underscores.

        Args:
            datasheet: A gspread Worksheet object to convert.

        Returns:
            A pandas DataFrame with normalized column names.
        """
        # Convert into a dataframe
        df = pd.DataFrame(data=datasheet.get_all_records())

        # Clean columns (it really is just adding Student Name to student_name
        df.columns = df.columns.str.lower().str.replace(" ", "_").str.replace("-", "_")
        return df

    @staticmethod
    def _save_backup_csv(rows: list, dataset: str) -> Path:
        """ Writes rows to a timestamped CSV next to the script and returns its path. """
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        path = DATA_DIR / f"backup_{dt.datetime.now():%Y-%m-%d_%H%M%S}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)

            if dataset == "tournament":
                writer.writerow(GoogleSheets.TOURNAMENT_COLUMN_TITLES)
            elif dataset == "top_100":
                writer.writerow(GoogleSheets.TOP_100_COLUMN_TITLES)

            writer.writerows(rows)
        return path

