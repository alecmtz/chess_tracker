import requests
import time
import logging

from requests import RequestException
import settings

log = logging.getLogger(__name__)


class ApiError(Exception):
    """The request failed (network, HTTP error, bad JSON, or rate limit retries exhausted).

    Different from "no data": get_* methods return None when the API answered but had nothing."""


class BaseClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()

    # ---------------- transport ----------------
    def _get(self, path: str, label: str, params: dict | None = None) -> dict:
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
                if attempt < settings.MAX_ATTEMPTS - 1:  # don't sleep after the last try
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

