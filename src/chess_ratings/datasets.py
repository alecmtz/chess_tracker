from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pandas as pd

import settings
import transform
from chess_api import ChessAPI
from cli import ask_days, ask_top_date, ask_tournaments_date
from dates import date_window


@dataclass(frozen=True)
class DatasetSpec:
    name: str                                               # what the user types in the menu
    prompts: dict[str, Callable[[], Any]]                   # param name -> function that asks the user
    keys: Callable[[list], list]                            # what to loop over
    fetch: Callable[[ChessAPI, str, dict], dict | None]     # (api, key, params) - > raw response or None
    transform: Callable[[dict, dict, list], pd.DataFrame]   # (raw, params, student_ids) -> DataFrame, raw col names
    columns: dict                                           # raw field -> sheet header (the single schema)
    sheet_title: str                                        # {today} is filled in with today's date
    run_id: str                                             # raw-file name; {param} placeholders get the user's answers
    student_list: str                                       # get the student list for the spec
    country: str                                            # identify the datasets country


# -------------------- US --------------------
# ---------------- tournament ----------------
def fetch_tournament(api, key, params) -> dict | None:
    start, _ = date_window(params)
    return api.get_tournament_data(player_id=key, stop_before=start)


def transform_tournament(raw, params, student_ids) -> pd.DataFrame:
    start, end = date_window(params)
    df = transform.tournament_dataframe(data=raw)
    return transform.filter_tournaments(df=df, student_ids=student_ids, start=start, end=end)


US_TOURNAMENT = DatasetSpec(
    name="tournament",
    prompts={"days": ask_days, "date": ask_tournaments_date},
    keys=lambda student_ids: student_ids,
    fetch=fetch_tournament,
    transform=transform_tournament,
    columns={
        "Student Id": "Student ID",
        "event.endDate": "Tournament End Date",
        "event.stateCode": "Tournament State",
        "event.name": "Event",
        "sectionName": "Section",
        "ratingSource": "Rating Source",
        "preRating": "Pre-Rating",
        "postRating": "Post-Rating",
        "format": "Format",
        "ratingSystem": "Rating System",
    },
    sheet_title="tournament_{today}",
    run_id="tournament",
    student_list=settings.US_STUDENT_ID_COLUMN,
    country="usa"
)


# ---------------- top 100 ----------------
def fetch_top_100(api, key, params) -> dict | None:
    return api.get_top_players(age=key, date=params["date"])


def transform_top_100(raw, params, student_ids) -> pd.DataFrame:
    return transform.filter_top_students(transform.top_100_dataframe(data=raw), student_ids=student_ids)


US_TOP_100 = DatasetSpec(
    name="100",
    prompts={"date": ask_top_date},
    keys=lambda _: settings.AGES,
    fetch=fetch_top_100,
    transform=transform_top_100,
    columns={
        "ordinal": "Position",
        "id": "Student Id",
        "age": "Age",
        "gender": "Gender",
        "rating": "Rating",
        "stateRep": "State",
        "category": "Age Category",
        "ratingSource": "Rating Source",
        "reportDate": "Report Date",
    },
    sheet_title="top-100_{today}",
    run_id="top-100",  # run_id="top-100_{date}",
    student_list=settings.US_STUDENT_ID_COLUMN,
    country="usa"
)


# ---------------- member ----------------
def fetch_members(api, key, params) -> dict | None:
    return api.get_members(player_id=key)


def transform_members(raw, params, student_ids) -> pd.DataFrame:
    return transform.filter_members_ratings(transform.members_dataframe(data=raw), student_ids)


US_MEMBER = DatasetSpec(
    name="member",
    prompts={},
    keys=lambda student_ids: student_ids,
    fetch=fetch_members,
    transform=transform_members,
    columns={
        "id": "Student ID",
        "fideId": "Fide ID",
        "gender": "Gender",
        "rank": "Rank",
        "stateRank": "State Rank",
        "stateRep": "State Rep",
        "fideCountry": "Fide Country",
        "rating": "Rating",
        "ratingSystem": "Rating System",
        "isProvisional": "Is Provisional",
        "floor": "Floor",
        "status": "Status",
        "expirationDate": "Expiration Date"
    },
    sheet_title="members_{today}",
    run_id="members",
    student_list=settings.US_STUDENT_ID_COLUMN,
    country="usa"
)

# -------------------- CAN --------------------
# ---------------- member ----------------
CAN_MEMBER = DatasetSpec(
    name="member",
    prompts={},
    keys=lambda student_ids: student_ids,
    fetch=fetch_members,
    transform=transform_members,
    columns={
        "cfc_id": "Student ID",
        "fide_id": "Fide ID",
        "addr_city": "City",
        "addr_province": "Province",
        "regular_rating": "Regular Rating",
        "quick_rating": "Quick Rating",
    },
    sheet_title="can_members_{today}",
    run_id="can_members",
    student_list=settings.CAN_STUDENT_ID_COLUMN,
    country="can"
)

# ---------------- tournament ----------------
CAN_TOURNAMENT = DatasetSpec(
    name="tournament",
    prompts={},
    keys=lambda student_ids: student_ids,
    fetch=fetch_members,
    transform=transform_members,
    columns={
        "cfc_id": "Student ID",
        "fide_id": "Fide ID",
        "name": "Tournament Name",
        "date_end": "Tournament End Date",
        "rating_type": "Rating Type",
        "games_played": "Games Played",
        "score": "Score",
        "rating_pre": "Pre Rating",
        "rating_perf": "Perf Rating",
        "rating_post": "Post Rating",
        "rating_indicator": "Highest Rating"
    },
    sheet_title="can_tournament_{today}",
    run_id="can_tournament",
    student_list=settings.CAN_STUDENT_ID_COLUMN,
    country="can"
)

# Storing datasets as a dict w/ the key being the name of the dataset and the value is the dataclass to work with
ALL_DATASETS = (US_TOURNAMENT, US_TOP_100, US_MEMBER, CAN_MEMBER, CAN_TOURNAMENT)

usa_dict = {dataset.name: dataset for dataset in ALL_DATASETS if dataset.country == "usa"}
can_dict = {dataset.name: dataset for dataset in ALL_DATASETS if dataset.country == "can"}

DATASETS = {
    "usa": usa_dict,
    "can": can_dict
}
