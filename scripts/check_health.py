#!/usr/bin/env python3
"""Fails the workflow, after publishing, when the oil data has stopped updating.

A build that can't reach EIA still publishes the last good figures, marked stale, so without this check the run stays
green: from 18 Dec 2026 to 1 Jan 2027 EIA refused every request and nothing said so. One bad run is tolerated.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import sys

MAX_UNVERIFIED = timedelta(hours=18)
MAX_REPORT_DELAY = timedelta(hours=24)


def problems(snapshot: dict, now: datetime) -> list[str]:
    found = []
    eia = snapshot.get("eia") or {}
    if eia.get("status") != "live":
        verified = eia.get("verified_at")
        if not verified or now - datetime.fromisoformat(verified) > MAX_UNVERIFIED:
            found.append(f"EIA data could not be refreshed since {verified or 'an unknown time'}: {'; '.join(snapshot.get('errors') or [])}")
    due = (snapshot.get("next_report") or {}).get("release_utc")
    if not due:
        found.append("The next EIA report's date is missing.")
    elif now - datetime.fromisoformat(due) > MAX_REPORT_DELAY:
        found.append(f"The EIA report due {due} is still not on the app.")
    return found


def main(path: str) -> int:
    with open(path, encoding="utf-8") as handle:
        found = problems(json.load(handle), datetime.now(timezone.utc))
    for problem in found:
        print(f"::error::{problem}")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
