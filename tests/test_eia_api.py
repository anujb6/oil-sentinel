import sys
from datetime import date
from pathlib import Path

import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from eia_api import EiaApi, EiaApiError

KEY = "secret-key-123"


class Reply:
    def __init__(self, rows=(), total=None, status=200):
        self.status_code, self.rows, self.total = status, list(rows), total

    def json(self):
        return {"response": {"total": self.total if self.total is not None else len(self.rows), "data": self.rows}}


class Session:
    def __init__(self, *replies):
        self.replies, self.calls = list(replies), []

    def get(self, url, **kwargs):
        self.calls.append(kwargs["params"])
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def row(period, value):
    return {"period": period, "value": value}


def api(session, key=KEY):
    return EiaApi(key, session, wait=lambda _s: None)


def test_returns_oldest_first_and_skips_empty_values():
    session = Session(Reply([row("2026-12-25", "428269"), row("2026-12-18", None), row("2026-12-11", 422481)]))
    assert api(session).observations("S") == [("2026-12-11", 422481.0), ("2026-12-25", 428269.0)]


def test_reads_pages_to_the_end_or_to_the_date_asked_for():
    pages = lambda: (Reply([row("2026-01-02", 2)], total=3), Reply([row("2009-01-02", 1)], total=3), Reply([row("1990-01-02", 0.5)], total=3))
    everything, recent = Session(*pages()), Session(*pages())
    assert len(api(everything).observations("S")) == 3 and [c.get("offset") for c in everything.calls] == [None, 1, 2]
    assert len(api(recent).observations("S", since=date(2009, 12, 1))) == 2


def test_retries_server_errors_but_not_a_refused_key():
    assert api(Session(Reply(status=503), requests.ConnectionError("x"), Reply([row("2026-12-25", 1)]))).observations("S")
    refused = Session(Reply(status=403))
    with pytest.raises(EiaApiError, match="HTTP 403"):
        api(refused).observations("S")
    assert len(refused.calls) == 1


def test_errors_never_carry_the_key():
    leak = requests.ConnectionError(f"https://api.eia.gov/v2/seriesid/S?api_key={KEY}")
    with pytest.raises(EiaApiError) as caught:
        api(Session(leak, leak, leak)).observations("S")
    assert KEY not in str(caught.value) and "ConnectionError" in str(caught.value)


def test_a_missing_key_is_named():
    with pytest.raises(EiaApiError, match="EIA_API_KEY is not set"):
        api(Session(), key=None).observations("S")
