from __future__ import annotations
from typing import TYPE_CHECKING

from datetime import datetime, timedelta
from paths import DATA_DIR
from collections import Counter

from cli import ask_dataset
from datasets import DATASETS
from chess_api import ChessAPI, ApiError
from google_sheets import GoogleSheets
from raw_storage import RawStorage

if TYPE_CHECKING:
    import datasets as ds

import json
import time
import csv
import transform
import pandas as pd
import sys


def run_pipeline(job: ds.DatasetSpec, params: dict, student_ids: list, api: ChessAPI, sheets: GoogleSheets) -> None:
    start = time.time()
    storage = RawStorage(run_id=job.run_id)

    # Extract: skip keys we already have, don't record failures so a re-run retries them
    saved = storage.load()
    if saved:
        print(f"Resuming: {len(saved)} already saved.")

    failed = {}
    for key in job.keys(student_ids):
        print(f"Da key: {key}")
        if key in saved:
            continue
        try:
            response = job.fetch(api, key, params)
        except ApiError as error:
            print(f"Failed {key}: {error}")
            failed[key] = error


def main():
    print("\n****************** WELCOME TO THE LIFE OF AUTOMATION ******************\n")

    # Initialize google sheets, chess org and data store
    gs = GoogleSheets()
    chess_api = ChessAPI()
    student_ids = gs.get_student_ids()

    while True:
        choice = ask_dataset(datasets=DATASETS)
        if choice is None:
            print("Goodbye! ;)")
            return

        # Get params from user - fetch the prompt for the job the user selected
        params = {name: func() for name, func in choice.prompts.items()}  # Store as dict {"days": 7}

        try:
            run_pipeline(job=choice, params=params, student_ids=student_ids, api=chess_api, sheets=gs)
        except KeyboardInterrupt:
            print("\nProgram interrupted by user. Exiting...")
            sys.exit(130)

        print("****************** END OF THE PROGRAM ******************\n")


if __name__ == "__main__":
    main()
