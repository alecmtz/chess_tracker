from datetime import date, timedelta

import pandas as pd


def members_dataframe(data: dict) -> pd.DataFrame:
    data = [
        {**ratings}
        for key, ratings in data.items()
        if ratings is not None
    ]

    df = pd.json_normalize(
        data=data,
        record_path="ratings",
        meta=["fideId", "gender", "rank", "stateRank", "id", "stateRep", "expirationDate", "fideCountry", "status"],
        errors="ignore"  # in the event of having missed data it will be set as NaN
    )
    return df


def top_100_dataframe(data: dict) -> pd.DataFrame:
    records = [
        {**data, "category": category}
        for category, data in data.items()
        if data is not None
    ]

    return pd.json_normalize(
        records,
        record_path="topPlayers",
        meta=["category", "reportDate", "ratingSource"],
        errors="ignore"  # in the event of having missed data it will be set as NaN
    )


# Private method
def tournament_dataframe(data: dict) -> pd.DataFrame:
    # Create list to collect data in a cheap python container (dict), build the df once at the end
    sections = []
    for player_id, raw_data in data.items():
        if raw_data is not None:
            for s in raw_data["items"]:
                # Check rating records is not empty
                if s.get("ratingRecords"):
                    # Add student id into the dictionary with the rest of all the items from the api response
                    sections.append({**s, "Student Id": player_id})  # copy + inject id

    # Create the dataframe in one go
    return pd.json_normalize(
        sections,
        record_path="ratingRecords",
        meta=[
            "Student Id", "sectionName", "format", "ratingSystem",
            ["event", "name"], ["event", "stateCode"], ["event", "endDate"]
        ],
        errors="ignore"     # in the event of having missed data it will be set as NaN
    )


def filter_top_students(df: pd.DataFrame, student_ids: list) -> pd.DataFrame:
    # Convert every ID to a str then collect them on a set to avoid duplicates
    my_ids = set(map(str, student_ids))
    # Find top students, create new df and reset index to 0
    return df[df["id"].isin(my_ids)].reset_index(drop=True)


def filter_tournaments(df: pd.DataFrame, student_ids: list, start: str, end: str) -> pd.DataFrame:
    if df.empty:
        return df

    # Only get students from the list provided
    df = df[df["Student Id"].isin(student_ids)]

    # Get rows that are within the date window
    in_window = df["event.endDate"].between(start, end)

    return df[in_window].reset_index(drop=True)


def filter_members_ratings(df: pd.DataFrame, student_ids: list) -> pd.DataFrame:
    # Convert every ID to a str then collect them on a set to avoid duplicates
    student_ids = set(map(str, student_ids))
    keep = ["R", "Q", "B"]

    # Only get students from the list provided & exclude online ratings
    df = df[
        df["id"].isin(student_ids) &
        df["ratingSystem"].isin(keep)
    ].reset_index(drop=True)

    print(df)
    return df

