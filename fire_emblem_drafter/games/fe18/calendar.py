"""Verified chapter free-turn counts and dated tournament deadlines.

Dates are not inferred for chapters whose complete calendar is unverified.
A date for a named quest or recruit is tracked separately.
"""

from datetime import datetime, timedelta

# Free-action periods from the route walkthroughs.
TURNS = {
    "cai": (0, 0, 32, 24, 104, 120, 120, 172, 32, 120, 28, 92),
    "dietrich": (0, 0, 0, 56, 76, 96, 64, 40, 160, 20, 116, 92),
    "theodora": (0, 0, 0, 24, 52, 114, 148, 116, 119, 88, 112, 32),
    "leda": (0, 0, 0, 58, 120, 76, 120, 36, 204, 68, 85, 80),
    "salvation": (0, 36, 36, 56, 76, 84),
}
# The countdown ends at noon on the documented Heroic Games battle date.
DEADLINES = {
    "cai": {4: "1449-03-07", 5: "1449-04-10", 7: "1449-07-09", 8: "1449-09-01",
            10: "1449-10-15", 12: "1449-11-27"},
    "dietrich": {4: "1449-04-10", 6: "1449-05-28", 7: "1449-06-15", 10: "1449-10-04",
                 11: "1449-11-03", 12: "1449-11-27"},
    "theodora": {4: "1449-03-07", 5: "1449-03-21", 7: "1449-05-28", 10: "1449-09-16",
                 11: "1449-10-15", 12: "1449-10-24"},
    "leda": {5: "1449-05-07", 6: "1449-05-28", 8: "1449-07-09", 9: "1449-09-01",
             10: "1449-10-15", 12: "1449-11-27"},
}


def start_date(route, chapter):
    deadline = DEADLINES.get(route, {}).get(chapter)
    if deadline is None:
        return None
    return datetime.fromisoformat(deadline) + timedelta(hours=12 - 6 * TURNS[route][chapter - 1])


def action_date(route, chapter, turn):
    start = start_date(route, chapter)
    return (start + timedelta(hours=turn * 6)).isoformat(timespec="minutes") if start else ""


def contact_turn(route, chapter, month, date):
    start = start_date(route, chapter)
    if start is None:
        return 0
    first = datetime.fromisoformat("1449-" + date) if date else datetime(1449, month, 1) if month else start
    return max(0, int((first - start).total_seconds() // (6 * 3600)))


def weekly_turns(route, chapter):
    length = TURNS[route][chapter - 1]
    if not length:
        return ()
    start = start_date(route, chapter)
    if start is None:
        # Chapter entry resets activities. Use conservative full-week spacing
        # when the precise weekday of entry is not documented.
        return tuple(range(0, length, 28))
    sunday = (6 - start.weekday()) % 7
    boundary = start.replace(hour=0, minute=0) + timedelta(days=sunday)
    if boundary <= start:
        boundary += timedelta(days=7)
    first = int((boundary - start).total_seconds() // (6 * 3600))
    return (0,) + tuple(range(first, length, 28))
