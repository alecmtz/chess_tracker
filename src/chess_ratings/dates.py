import calendar
from datetime import date, timedelta


def date_window(params: dict) -> tuple[str, str]:
    """Return (start, end) as 'YYYY-MM-DD' from either {'days': n} or {'date': 'YYYY-MM'}."""
    if "days" in params:
        today = date.today()
        start = (today - timedelta(days=params["days"])).isoformat()
        end = today.isoformat()
        return start, end

    year, month = map(int, params["date"].split("-"))
    last_day = calendar.monthrange(year, month)[1]  # handles 28/29/30/31
    start = date(year, month, 1).isoformat()
    end = date(year, month, last_day).isoformat()
    return start, end

