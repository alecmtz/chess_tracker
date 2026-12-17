from __future__ import annotations

import csv
import logging
import sys
import time
from datetime import datetime
from typing import TYPE_CHECKING

import paths
from chess_api import ApiError, ChessAPI
from cli import ask_dataset, ask_sub_option, ask_country
from datasets import DATASETS
from google_sheets import GoogleSheets
from raw_storage import RawStorage

if TYPE_CHECKING:
    import datasets as ds


log = logging.getLogger(__name__)


def run_pipeline(spec: ds.DatasetSpec, student_ids: list, api: ChessAPI, sheets: GoogleSheets,
                 params: dict | None = None) -> None:
    start = time.time()
    today = datetime.now().astimezone().strftime("%Y-%m-%d, %H:%M:%S")
    # storage = RawStorage(run_id=spec.run_id.format(**params))   # How format **params work?
    storage = RawStorage(run_id=spec.run_id)  # How format **params work?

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

    # ---------------- Report ----------------
    _write_report(spec, saved, failed)
    elapsed = int(time.time() - start)
    log.info("Done: %d rows, %d not found, %d failed, runtime %dm %ds",
             len(df), sum(v is None for v in saved.values()), len(failed), elapsed // 60, elapsed % 60)


def _write_report(spec, saved: dict, failed: dict) -> None:
    rows = [(key, "no_data_found", "") for key, data in saved.items() if data is None]
    rows += [(key, "failed", reason) for key, reason in failed.items()]
    if not rows:
        return

    paths.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = paths.REPORT_DIR / f"report_{spec.name}_{datetime.now():%Y-%m-%d_%H%M}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["key", "status", "detail"])
        writer.writerows(rows)
    log.info("Report written to %s", path)


def main():
    print("\n****************** WELCOME TO THE LIFE OF AUTOMATION ******************\n")

    # Initialize google sheets, chess org, get student ids
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    gs = GoogleSheets()
    chess_api = ChessAPI()
    params = None

    while True:

        country = ask_country(options=DATASETS.keys())

        if country is None:
            print("Goodbye! ;)")
            return

        choice = ask_dataset(datasets=DATASETS.get(country))
        student_ids = gs.get_student_ids(students=choice.student_list)   # reset student ids at the end of the run?

        print(f"the choice: {choice.student_list}")
        print(student_ids)

        # # Get params from user - fetch the prompt for the job the user selected
        # # If dataset has more than 1 option ask user again for a choice
        # prompts = choice.prompts
        #
        # if prompts:
        #     name = next(iter(prompts)) if len(prompts) == 1 else ask_sub_option(options=prompts)
        #     params = {name: prompts[name]()}    # Call the function that the user choose
        #     print("params in main: ", params)
        #
        # try:
        #     run_pipeline(spec=choice, params=params, student_ids=student_ids, api=chess_api, sheets=gs)
        # except KeyboardInterrupt:
        #     print("\nProgram interrupted by user. Exiting...")
        #     sys.exit(130)
        #
        # print("****************** END OF THE PROGRAM ******************\n")
        # print("                   (Now a sassy dance)                   \n")


if __name__ == "__main__":
    main()
