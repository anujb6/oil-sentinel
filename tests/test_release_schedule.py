import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from release_schedule import HOLIDAY_RELEASES, ReleaseSchedule
from update import next_report_sentence


def test_holiday_weeks_use_the_moved_release():
    r = ReleaseSchedule().release_for(date(2027, 1, 15))
    assert r['release_utc'] == '2027-01-21T17:00+00:00'  # noon Eastern
    assert r['holiday'] == 'Martin Luther King Jr. Day' and r['source'] == 'EIA schedule'
    assert ReleaseSchedule().release_for(date(2027, 7, 2))['release_utc'] == '2027-07-08T16:00+00:00'  # EDT


def test_other_weeks_use_wednesday_1030_eastern_in_both_daylight_seasons():
    s = ReleaseSchedule()
    assert s.next_after(date(2026, 12, 25))['release_utc'] == '2027-01-06T15:30+00:00'  # EST
    assert s.release_for(date(2027, 7, 9))['release_utc'] == '2027-07-14T14:30+00:00'  # EDT


def test_every_listed_week_is_a_friday_released_the_thursday_after():
    for week, moved in HOLIDAY_RELEASES.items():
        assert week.weekday() == 4 and (moved.release.date() - week).days == 6


def test_weeks_past_the_list_say_they_use_the_standard_rule():
    assert ReleaseSchedule().release_for(date(2028, 1, 21))['source'] == 'standard rule'


def test_spoken_line():
    assert next_report_sentence({'release_eastern': 'Thu 12 Nov, 12:00 PM ET', 'holiday': 'Veterans Day'}) == 'Next report due Thu 12 Nov, 12:00 PM ET, moved for Veterans Day. '
    assert next_report_sentence({}) == ''
