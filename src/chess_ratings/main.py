from __future__ import annotations
from typing import TYPE_CHECKING

from datetime import datetime

from cli import ask_dataset
from datasets import DATASETS
from chess_api import ChessAPI, ApiError
from google_sheets import GoogleSheets
from raw_storage import RawStorage

if TYPE_CHECKING:
    import datasets as ds

import logging
import time
import csv
import sys

log = logging.getLogger(__name__)


def run_pipeline(spec: ds.DatasetSpec, params: dict, student_ids: list, api: ChessAPI, sheets: GoogleSheets) -> None:
    start = time.time()
    today = datetime.today().strftime("%Y-%m-%d, %H:%M:%S")
    print(f"de params: ")
    print({**params})
    storage = RawStorage(run_id=spec.run_id.format(**params))   # How format **params work?

    # Extract: skip keys we already have, don't record failures so a re-run retries them
    saved = storage.load()
    if saved:
        log.info("Resuming: %d already saved.", len(saved))

    failed = {}
    keys = spec.keys(student_ids)
    for number, key in enumerate(keys, start=1):
        if key in saved:
            continue
        try:
            response = spec.fetch(api, key, params)
        except ApiError as error:
            failed[key] = str(error)        # not saved, so the next run retries it
            log.warning("Failed %s: %s", key, error)
            continue
        if response is None:
            log.info("No data for %s", key)
        storage.save(key=key, data=response)
        log.info("COMPLETED %d/%d", number, len(keys))

    # Transform
    saved = storage.load()
    df = spec.transform(saved, params, student_ids)

    # Load
    if df.empty:
        log.warning("No rows to load for '%s'", spec.name)
    else:
        headers = list(spec.columns.values())
        df = df.rename(columns=spec.columns)[headers]
        sheets.write(df, title=spec.sheet_title.format(today=today), headers=headers)


def main():
    print("\n****************** WELCOME TO THE LIFE OF AUTOMATION ******************\n")

    # Initialize google sheets, chess org, get student ids
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    gs = GoogleSheets()
    chess_api = ChessAPI()
    student_ids = gs.get_student_ids()[:5]

    while True:
        choice = ask_dataset(datasets=DATASETS)
        if choice is None:
            print("Goodbye! ;)")
            return

        # Get params from user - fetch the prompt for the job the user selected
        params = {name: func() for name, func in choice.prompts.items()}  # Store as dict {"days": 7}

        try:
            run_pipeline(spec=choice, params=params, student_ids=student_ids, api=chess_api, sheets=gs)
        except KeyboardInterrupt:
            print("\nProgram interrupted by user. Exiting...")
            sys.exit(130)

        print("****************** END OF THE PROGRAM ******************\n")


if __name__ == "__main__":
    main()
