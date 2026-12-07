from dataclasses import dataclass
from typing import Callable, Any

from cli import ask_days, ask_date

import settings
import transform


@dataclass(frozen=True)
class DatasetSpec:
    name: str                                   # what the user types in the menu
    prompts: dict[str, Callable[[], Any]]       # param name -> function that asks the user
    params: tuple                               # questions to ask up front (names registered in main.PROMPTS)
    keys: Callable[[list], list]                # what to loop over; None = the student IDs
    fetch: Callable                             # (api, key, params) - > raw response or None
    transform: Callable                         # (raw {key: response}, params, student_ids) -> DataFrame, raw col names
    columns: dict                               # raw field -> sheet header (the single schema)
    sheet_title: str                            # {today} is filled in with today's date
    run_id: str                                 # raw-file name; {param} placeholders get the user's answers


# ---------------- tournament ----------------
def fetch_tournament(api, key, params):
    return api.get_tournament_data(player_id=key)


def transform_tournament(raw, params, student_ids):
    return transform.filter_recent_tournaments(df=transform.tournament_dataframe(data=raw), days=params["days"])


TOURNAMENT = DatasetSpec(
    name="tournament",
    prompts={"days": ask_days},
    params=("days",),
    keys=lambda student_ids: student_ids,
    fetch=fetch_tournament,
    transform=transform_tournament,
    columns={
        "Student Id": "Student Id",
        "event.endDate": "Tournament End Date",
        "event.stateCode": "Tournament State",
        "event.name": "Event",
        "sectionName": "Section",
        "ratingSource": "Rating System",
        "preRating": "Pre-Rating",
        "postRating": "Post-Rating",
    },
    sheet_title="{today}",
    run_id="tournament"
)


# ---------------- top 100 ----------------
def fetch_top_100(api, key, params):
    date = None if params["date"] == "current" else params["date"]
    print(f"what is api, key, params: ", api, key, params)
    return api.get_top_players(age=key, date=date)


def transform_top_100(raw, params, student_ids):
    return transform.filter_top_students(transform.top_100_dataframe(data=raw), student_ids=student_ids)


TOP_100 = DatasetSpec(
    name="100",
    prompts={"date": ask_date},
    params=("date",),
    keys=lambda _: settings.AGES,
    fetch=fetch_top_100,
    transform=transform_top_100,
    columns={
        "ordinal": "Position",
        "id": "Student Id",
        "gender": "Gender",
        "rating": "Rating",
        "stateRep": "State",
        "category": "Age",
        "reportDate": "Report Date",
    },
    sheet_title="top-100 {today}",
    run_id="100_{date}",
)

# Storing datasets as a dict w/ the key being the name of the dataset and the value is the dataclass to work with
DATASETS = {dataset.name: dataset for dataset in (TOURNAMENT, TOP_100)}

