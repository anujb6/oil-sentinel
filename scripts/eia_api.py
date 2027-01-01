"""EIA's official data service (API v2), read with the free key in the EIA_API_KEY environment variable.

Since 18 Dec 2026 EIA's website answers 403 to this app's downloads of its .xls files, so every EIA number comes from
the API. Requests go out as the plain `requests` client: EIA's front end also refuses this app's own User-Agent, and the key already
says who is calling. The API only takes its key in the URL, and `requests` puts the URL in its error messages, so every failure is
re-raised as an EiaApiError that names the series and the reason but never the URL.
"""
from __future__ import annotations

from datetime import date
import time

import requests

BASE_URL = "https://api.eia.gov/v2/seriesid/"
KEY_VARIABLE = "EIA_API_KEY"
TIMEOUT_SECONDS = 45
ATTEMPTS = 3
RETRY_WAIT_SECONDS = 4
SERVER_ERROR = 500
TOO_MANY_REQUESTS = 429


class EiaApiError(RuntimeError):
    """An EIA request that failed; its message is safe to log."""


class EiaApi:
    def __init__(self, key: str | None, session: requests.Session, wait=time.sleep):
        self._key = (key or "").strip()
        self._session = session
        self._wait = wait

    def observations(self, series_id: str, since: date | None = None) -> list[tuple[str, float]]:
        """A series' (ISO date, value) pairs, oldest first. EIA sends 5,000 rows a page, newest first: pages are read
        until the series ends or, when `since` is given, until they reach that date."""
        found: dict[str, float] = {}
        offset = 0
        while True:
            body = self._page(series_id, offset)
            try:
                rows, total = body["response"]["data"], int(body["response"]["total"])
                page = {str(row["period"]): row["value"] for row in rows}
            except (KeyError, TypeError, ValueError):
                raise EiaApiError(f"{series_id}: unexpected response shape") from None
            for period, value in page.items():
                try:
                    found[period] = float(value)
                except (TypeError, ValueError):
                    continue  # EIA leaves a withheld or missing value empty
            offset += len(rows)
            if not rows or offset >= total or (since and min(page) <= since.isoformat()):
                break
        if not found:
            raise EiaApiError(f"{series_id}: no observations")
        return sorted(found.items())

    def _page(self, series_id: str, offset: int) -> dict:
        if not self._key:
            raise EiaApiError(f"{KEY_VARIABLE} is not set")
        params = {"api_key": self._key, **({"offset": offset} if offset else {})}
        reason = ""
        for attempt in range(ATTEMPTS):
            if attempt:
                self._wait(RETRY_WAIT_SECONDS * attempt)
            try:
                response = self._session.get(BASE_URL + series_id, params=params, timeout=TIMEOUT_SECONDS)
                if response.status_code == requests.codes.ok:
                    return response.json()
                reason = f"HTTP {response.status_code}"
                if response.status_code < SERVER_ERROR and response.status_code != TOO_MANY_REQUESTS:
                    break  # a refused key or an unknown series will not change on a retry
            except (requests.RequestException, ValueError) as exc:
                reason = type(exc).__name__
        raise EiaApiError(f"{series_id}: {reason}")
