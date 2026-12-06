import pandas as pd
from datetime import date, timedelta

TOURNAMENT_COLUMNS = {
    "event.endDate": "Tournament End Date",
    "event.stateCode": "Tournament State",
    "event.name": "Event",
    "sectionName": "Section",
    "ratingSource": "Rating System",
    "preRating": "Pre-Rating",
    "postRating": "Post-Rating",
}

TOP_100_COLUMNS = {
    "ordinal": "Position",
    "id": "Student Id",
    "gender": "Gender",
    "rating": "Rating",
    "stateRep": "State",
    "category": "Age",
    "reportDate": "Report Date"
}


def to_dataframe(data: dict, request: str) -> pd.DataFrame:
    if request == "tournament":
        return tournament_dataframe(data=data)
    elif request == "100":
        return top_100_dataframe(data=data)


def top_100_dataframe(data: dict) -> pd.DataFrame:
    records = [
        {**data, "category": category}
        for category, data in data.items()
        if data is not None
    ]

    print(records[:1])

    df = pd.json_normalize(
        records,
        record_path="topPlayers",
        meta=["category", "reportDate"]
    )
    return df.rename(columns=TOP_100_COLUMNS)[list(TOP_100_COLUMNS.values())]


# Private method
def tournament_dataframe(data: dict) -> pd.DataFrame:
    # Create list to collect data in a cheap python container (dict), build the df once at the end
    sections = []
    for player_id, data in data.items():
        if data is not None:
            for s in data["items"]:
                # Check rating records is not empty
                s.get("ratingRecords")
                # Add student id into the dictionary with the rest of all the items from the api response
                sections.append({**s, "Student Id": player_id})  # copy + inject id

    # Create the dataframe in one go
    df = pd.json_normalize(
        sections,
        record_path="ratingRecords",
        meta=["Student Id", "sectionName", ["event", "name"], ["event", "stateCode"], ["event", "endDate"]],
    )
    return df.rename(columns=TOURNAMENT_COLUMNS)[["Student Id", *TOURNAMENT_COLUMNS.values()]]


def filter_top_students(df: pd.DataFrame, student_ids) -> pd.DataFrame:
    my_ids = set(map(str, student_ids))
    return df[df["Student Id"].isin(my_ids)].reset_index(drop=True)


def filter_recent_tournaments(df: pd.DataFrame, days: int = 7, today: date | None = None) -> pd.DataFrame:
    today = today or date.today()
    cutoff = pd.Timestamp(today - timedelta(days=days))
    end_dates = pd.to_datetime(df["Tournament End Date"])
    df = df[end_dates >= cutoff]
    return df
