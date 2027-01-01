"""When the next EIA Weekly Petroleum Status Report comes out.

EIA's rule: Wednesday 10:30 a.m. Eastern, five days after the Friday the data week ends. Holiday weeks move to
another day and time. EIA's website refuses this app's requests, so the moves it lists on SCHEDULE_URL are copied here
(read on 1 Jan 2027, through January 2028); later weeks use the standard rule until the list is extended.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

SCHEDULE_URL = "https://www.eia.gov/petroleum/supply/weekly/schedule.php"
EASTERN = ZoneInfo("America/New_York")
STANDARD_RELEASE_DELAY_DAYS = 5  # Friday week end -> Wednesday
STANDARD_RELEASE_TIME = time(10, 30)
DAYS_PER_WEEK = 7


@dataclass(frozen=True)
class HolidayRelease:
    release: datetime  # aware, Eastern
    holiday: str


def _noon_thursday(year: int, month: int, day: int, holiday: str) -> HolidayRelease:
    return HolidayRelease(datetime(year, month, day, 12, 0, tzinfo=EASTERN), holiday)


# Data week's Friday -> its moved release.
HOLIDAY_RELEASES = {
    date(2026, 11, 6): _noon_thursday(2026, 11, 12, "Veterans Day"),
    date(2027, 1, 15): _noon_thursday(2027, 1, 21, "Martin Luther King Jr. Day"),
    date(2027, 2, 12): _noon_thursday(2027, 2, 18, "Presidents' Day"),
    date(2027, 5, 28): _noon_thursday(2027, 6, 3, "Memorial Day"),
    date(2027, 7, 2): _noon_thursday(2027, 7, 8, "Independence Day"),
    date(2027, 9, 3): _noon_thursday(2027, 9, 9, "Labor Day"),
    date(2027, 10, 8): _noon_thursday(2027, 10, 14, "Columbus Day"),
    date(2028, 1, 14): _noon_thursday(2028, 1, 20, "Martin Luther King Jr. Day"),
}


class ReleaseSchedule:
    """Answers when a given data week is released."""

    def __init__(self, exceptions: dict[date, HolidayRelease] | None = None):
        self.exceptions = HOLIDAY_RELEASES if exceptions is None else exceptions

    def release_for(self, week_ending: date) -> dict:
        """The release of the data week ending on `week_ending` (a Friday), in UTC and Eastern."""
        special = self.exceptions.get(week_ending)
        if special is not None:
            at, holiday = special.release, special.holiday
        else:
            day = week_ending + timedelta(days=STANDARD_RELEASE_DELAY_DAYS)
            at, holiday = datetime.combine(day, STANDARD_RELEASE_TIME, tzinfo=EASTERN), None
        return {
            "week_ending": week_ending.isoformat(),
            "release_utc": at.astimezone(timezone.utc).isoformat(timespec="minutes"),
            "release_eastern": at.strftime("%a %d %b, %I:%M %p ET").replace(" 0", " "),
            "holiday": holiday,
            "source": "EIA schedule" if week_ending <= max(self.exceptions, default=date.min) else "standard rule",
        }

    def next_after(self, latest_week: date) -> dict:
        """The report after the latest one published: the next data week."""
        return self.release_for(latest_week + timedelta(days=DAYS_PER_WEEK))
