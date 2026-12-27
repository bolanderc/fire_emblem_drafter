"""Calendar windows and turn-to-date conversion for Fortune's Weave.

Chapter dates: https://yuphastemple.com/calendar/ and Anna's Notebook.
The free-period boundaries are modeled separately from battle cutscenes.
"""
from datetime import datetime, timedelta

# Documented free-turn counts, including additional periods within a chapter.
TURNS = {
    "cai": (0, 0, 32, 24, 104, 120, 120, 172, 32, 120, 28, 92),
    "dietrich": (0, 0, 0, 56, 76, 96, 64, 160, 160, 20, 116, 92),
    "theodora": (0, 0, 0, 24, 52, 114, 148, 116, 119, 88, 112, 32),
    "leda": (0, 0, 0, 58, 120, 76, 120, 36, 204, 68, 85, 80),
    "salvation": (0, 52, 68, 112, 152, 84),
}
DEADLINES = {
    "cai": {3: "1449-02-28", 4: "1449-03-07", 5: "1449-04-10", 6: "1449-05-20",
            7: "1449-07-09", 8: "1449-09-01", 9: "1449-09-11", 10: "1449-10-15",
            11: "1449-10-23", 12: "1449-11-27"},
    "dietrich": {4: "1449-04-10", 5: "1449-04-30", 6: "1449-05-28", 7: "1449-06-15",
                 8: "1449-07-31", 9: "1449-09-19", 10: "1449-10-04", 11: "1449-11-03", 12: "1449-11-27"},
    "theodora": {4: "1449-03-07", 5: "1449-03-21", 6: "1449-04-20", 7: "1449-05-28",
                 8: "1449-06-30", 9: "1449-07-31", 10: "1449-09-16", 11: "1449-10-15", 12: "1449-10-24"},
    "leda": {4: "1449-04-04", 5: "1449-05-07", 6: "1449-05-28", 7: "1449-06-28",
             8: "1449-07-09", 9: "1449-09-01", 10: "1449-10-15", 11: "1449-11-06", 12: "1449-11-27"},
    "salvation": {2: "1454-02-15", 3: "1454-03-06", 4: "1454-04-05", 5: "1454-05-15", 6: "1454-06-06"},
}
# (First period deadline, number of turns, second period start). The battle
# between periods advances the calendar but consumes no free-action turns.
_SPLIT = {
    ("dietrich", 8): ("1449-07-21", 120, "1449-07-21"),
    ("salvation", 2): ("1454-02-10", 36, "1454-02-11"),
    ("salvation", 3): ("1454-02-25", 36, "1454-02-26"),
    ("salvation", 4): ("1454-03-21", 56, "1454-03-22"),
    ("salvation", 5): ("1454-04-25", 76, "1454-04-26"),
}


def windows(route, chapter):
    """Return each free-action window as (turn offset, capacity, start)."""
    deadline = DEADLINES.get(route, {}).get(chapter)
    if deadline is None:
        return ()
    length = TURNS[route][chapter - 1]
    split = _SPLIT.get((route, chapter))
    if split:
        first_end, first_length, second_start = split
        first = datetime.fromisoformat(first_end) + timedelta(hours=12 - 6 * first_length)
        second = datetime.fromisoformat(second_start) + timedelta(hours=12)
        return ((0, first_length, first), (first_length, length - first_length, second))
    start = datetime.fromisoformat(deadline) + timedelta(hours=12 - 6 * length)
    return ((0, length, start),)


def start_date(route, chapter):
    periods = windows(route, chapter)
    return periods[0][2] if periods else None


def action_date(route, chapter, turn):
    periods = windows(route, chapter)
    if not periods:
        return ""
    offset, _, start = next(period for period in reversed(periods) if period[0] <= turn)
    return (start + timedelta(hours=(turn - offset) * 6)).isoformat(timespec="minutes")


def fit_turn(route, chapter, turn, duration):
    periods = windows(route, chapter)
    for offset, size, _ in periods:
        candidate = max(offset, turn)
        if candidate + duration <= offset + size:
            return candidate
    return None if periods else turn


def contact_turn(route, chapter, month, date):
    periods = windows(route, chapter)
    if not periods or not (date or month):
        return 0
    year = periods[0][2].year
    first = datetime.fromisoformat(f"{year}-{date}") if date else datetime(year, month, 1)
    for offset, length, start in periods:
        if first <= start:
            return offset
        turn = offset + int((first - start).total_seconds() // (6 * 3600))
        if turn < offset + length:
            return turn
    return TURNS[route][chapter - 1]


def weekly_turns(route, chapter):
    length = TURNS[route][chapter - 1]
    if not length:
        return ()
    resets = {0}
    previous_week = None
    for offset, size, start in windows(route, chapter):
        week = (start - timedelta(days=(start.weekday() + 1) % 7)).date()
        if previous_week is not None and week != previous_week:
            resets.add(offset)
        last = start + timedelta(hours=6 * (size - 1))
        previous_week = (last - timedelta(days=(last.weekday() + 1) % 7)).date()
        sunday = (6 - start.weekday()) % 7
        boundary = start.replace(hour=0, minute=0) + timedelta(days=sunday)
        if boundary <= start:
            boundary += timedelta(days=7)
        first = int((boundary - start).total_seconds() // (6 * 3600))
        resets.update(range(offset + first, offset + size, 28))
    return tuple(sorted(resets))
