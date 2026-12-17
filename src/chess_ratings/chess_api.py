import logging
import time

import requests
from requests import RequestException

import settings

log = logging.getLogger(__name__)


class ApiError(Exception):
    """The request failed (network, HTTP error, bad JSON, or rate limit retries exhausted).

    Different from "no data": get_* methods return None when the API answered but had nothing.
    """


class ChessAPI:
    """Client for the US Chess API. One method per endpoint; transport lives in _get."""
    def __init__(self, base_url: str = settings.API_BASE_URL):
        self.base_url = base_url
        self.session = requests.Session()

    # ---------------- endpoints ----------------
    def get_tournament_data(self, player_id: int, stop_before: str | None = None) -> dict | None:
        """Fetch a player's sections, newest first, paging until the window is covered. stop_before: 'YYYY-MM-DD'.
        Stop once a page's oldest section ends before this date."""

        endpoint = f"members/{player_id}/sections"
        items = []

        label = f"member {player_id}"

        for page in range(settings.MAX_PAGES):
            res = self._get(
                path=endpoint,
                params={
                    "Offset": page * settings.SECTIONS_PAGE_SIZE,
                    "Size": settings.SECTIONS_PAGE_SIZE
                },
                label=label
            )

            if res is None:     # request failed after retries
                return None

            if res.get("items"):    # check student has tournament data
                batch = res["items"]
                items.extend(batch)
            else:
                return None

            if not res.get("hasNextPage"):
                break
            if stop_before and batch and batch[-1]["endDate"] < stop_before:
                break

        return {"items": items}     # returning data in its original format from API response

    def get_top_players(self, age: str, date: str):
        endpoint = f"top-players/{settings.RATING_TYPE}{age}"
        params = {
            "Date": date,
        }
        label = f"top-players {settings.RATING_TYPE} {age}"
        data = self._get(endpoint, params, label)
        return data if data.get("topPlayers") else None

    # ---------------- transport ----------------
    def _get(self, path: str, params: dict, label: str) -> dict:
        """GET + parse JSON with throttling and backoff on 429 Raises ApiError on failure."""
        url = f"{self.base_url}{path}"
        for attempt in range(settings.MAX_ATTEMPTS):
            time.sleep(settings.REQUEST_INTERVAL)
            try:
                response = self.session.get(url, params=params, timeout=settings.REQUEST_TIMEOUT)
                response.raise_for_status()
                return response.json()
            except RequestException as error:
                failed_response = error.response
                status = failed_response.status_code if failed_response is not None else None
                if status != 429:
                    raise ApiError(f"{label}: {error}") from error
                if attempt < settings.MAX_ATTEMPTS - 1:   # don't sleep after the last try
                    delay = self._backoff_delay(failed_response, attempt)
                    log.warning("Rate limited on %s, waiting %ss "
                                "(attempt %d/%d)", label, delay, attempt + 1, settings.MAX_ATTEMPTS)
                    time.sleep(delay)
        raise ApiError(f"{label}: rate limited, retries exhausted")

    @staticmethod
    def _backoff_delay(response: requests.Response, attempt: int) -> float:
        retry_after = response.headers.get("Retry-After")
        if retry_after and retry_after.isdigit():
            return min(int(retry_after), settings.MAX_DELAY)
        return min(settings.BASE_DELAY * 2 ** attempt, settings.MAX_DELAY)


