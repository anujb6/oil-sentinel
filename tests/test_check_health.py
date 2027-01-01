import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_health import problems

NOW = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)


def snapshot(status="live", verified="2027-01-01T05:00:00+00:00", due="2027-01-06T15:30+00:00"):
    return {"eia": {"status": status, "verified_at": verified}, "next_report": {"release_utc": due}, "errors": ["EIA us_crude: EiaApiError"]}


def test_fresh_data_and_one_bad_run_pass():
    assert problems(snapshot(), NOW) == []
    assert problems(snapshot("stale"), NOW) == []


def test_data_unverified_for_long_or_never_fails():
    assert "could not be refreshed" in problems(snapshot("stale", "2026-12-31T05:00:00+00:00"), NOW)[0]
    assert problems(snapshot("stale", None), NOW)


def test_a_report_a_day_late_fails_even_when_eia_answers():
    assert "still not on the app" in problems(snapshot(due="2026-12-30T15:30+00:00"), NOW)[0]
    assert problems(snapshot(due="2026-12-31T15:30+00:00"), NOW) == []
