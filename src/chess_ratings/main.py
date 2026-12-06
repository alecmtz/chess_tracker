import json
import time
import csv
import transform
import pandas as pd
import sys

from datetime import datetime, timedelta
from paths import DATA_DIR
from collections import Counter

from chess_api import ChessAPI
from google_sheets import GoogleSheets
from raw_storage import RawStorage


MAX_CONSECUTIVE_RATE_LIMITS = 5
AGES = ["7andUnder", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18"]  # "Under21", "50Plus", "65Plus"]

# Initialize google sheets, chess org and data store
google_sheets = GoogleSheets()
chess_api = ChessAPI()


def get_student_ids(gs: GoogleSheets) -> list:

    students_list = gs.get_students().get("student_id").to_list()
    original_list = len(students_list)
    set_list = len(set(students_list))

    # Check for duplicates
    if original_list != set_list:
        # Cast to dict to remove duplicates, then convert back to a list
        students_list = list(dict.fromkeys(students_list))
        print(f"{original_list - set_list} duplicates removed.")

    return students_list


def get_updated_ids(ids: list, raw_data: RawStorage):
    # Load data
    data = raw_data.load()

    # Cache local var
    student_ids = ids
    if data:
        print(f"Resuming: {len(data)} players already saved today {datetime.today().date()}")
        for existing_id in data:
            student_ids.remove(existing_id)

    return student_ids


def get_days_from_user() -> int:
    while True:
        try:
            days = int(input("How many days back? (1-15): "))
        except ValueError:
            print("Please enter a whole number.")
            continue
        if 0 < days < 16:
            return days
        print("Please enter a number ranging from 1 - 15.")


def get_dates_from_user() -> str | None:
    while True:
        answer = input("If you want current's month enter 'current' or a specific date 'YYYY-MM': ").lower()

        if answer == "current":
            return None
        else:
            try:
                date = datetime.strptime(answer, "%Y-%m")
                if date.year < 2014:
                    print("Please enter a year starting from 2014.")
                    continue
                else:
                    return datetime.strptime(answer, "%Y-%m").strftime("%Y-%m")
            except ValueError:
                print("Enter whole numbers (e.g 2026-04) or 'current' for the current month.")


def call_us_chess_data(raw_data: RawStorage, data_request: str, student_ids: list):
    if data_request == "tournament":
        for player_id in student_ids:

            # Call the API
            api_response = chess_api.get_tournament_data(player_id=player_id)

            # If we get data back save on disk immediately
            if api_response is not None:
                raw_data.save(player_id=player_id, data=api_response)
            else:
                raw_data.save(player_id=player_id, data=None)

    elif data_request == "100":
        date = get_dates_from_user()
        for age in AGES:
            print(f"Currently getting: {age}")

            # Call the API
            api_response = chess_api.get_top_players(age=age, date=date)

            if api_response is not None:
                raw_data.save(category=age, data=api_response)


def extract_data(data_request: str, student_ids: list, storage: RawStorage):
    ids = student_ids
    if data_request == "tournament":
        # Check if there's existing data before calling API
        updated_ids = get_updated_ids(ids=ids, raw_data=storage)

        # Update the student list
        if updated_ids:
            student_ids = updated_ids

    try:
        call_us_chess_data(data_request=data_request, student_ids=student_ids, raw_data=storage)
    except KeyboardInterrupt:
        print(f"\nProgram interrupted by user. Exiting..")
        sys.exit(130)


def load_data(data_request: str, data: pd.DataFrame):
    # Upload to google sheets
    if data_request == "tournament":
        google_sheets.load_tournament_data(df=data)
    elif data_request == "100":
        google_sheets.load_top_player_sheet(df=data)


def transform_data(data: dict, data_request: str, student_ids: list | None) -> pd.DataFrame:
    # Transform raw data into a dataframe
    df = transform.to_dataframe(data=data, request=data_request)

    if data_request == "tournament":
        # Get the num of days from user
        num_days = get_days_from_user()

        # Get last week tournament data
        df = transform.filter_recent_tournaments(df=df, days=num_days)
    elif data_request == "100":
        df = transform.filter_top_students(df=df, student_ids=student_ids)
    return df


def main():
    print("\n****************** WELCOME TO THE LIFE OF AUTOMATION ******************\n")

    while True:
        user_answer = input("Type 'tournament' or '100' (top-100) or 'exit': ").lower()

        if user_answer == 'tournament' or user_answer == '100':
            # Initialize storage
            raw_data_storage = RawStorage(section=user_answer)

            # Start time
            start = time.time()

            # ---------------- STEP 1: Extract Data ----------------
            # Fetch student IDS
            student_ids = get_student_ids(gs=google_sheets)

            extract_data(data_request=user_answer, student_ids=student_ids, storage=raw_data_storage)

            # ---------------- STEP 2: Load / Transform Data ----------------
            # Load data
            saved_data = raw_data_storage.load()

            df = transform_data(data_request=user_answer, student_ids=student_ids, data=saved_data)

            # ---------------- Step 3: Load data ----------------
            load_data(data_request=user_answer, data=df)

            # ---------------- GENERATE REPORT ----------------
            if user_answer == "tournament":
                today = f"{datetime.now():%Y-%m-%d_%H%M%S}"
                with open(DATA_DIR / f"missing_ids_{today}.csv", "w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(["player_id"])

                    # It's a dictionary
                    for p_id, data in saved_data.items():
                        if data is None:
                            writer.writerow([p_id])
                print(f"Missing IDs exported to missing_ids_{today}.csv")

            # ---------------- Stop Timer ----------------
            elapsed = time.time() - start
            minutes = int(elapsed // 60)
            seconds = int(elapsed % 60)
            print(f"Total runtime: {minutes}m {seconds}s")

            print("****************** END OF THE PROGRAM ******************\n")
            print("                   (Now a sassy dance)                   \n")

        elif user_answer == 'exit':
            print("Goodbye! ;)")
            return False
        else:
            print("Whooops.. try again. Please type 'tournament' or '100'")


if __name__ == "__main__":
    main()
