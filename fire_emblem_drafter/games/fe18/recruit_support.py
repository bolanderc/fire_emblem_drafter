"""Source-backed support gains and calendar-sensitive dining costs."""
from datetime import datetime
from .supports import PAIR_DATA

AFFINITY_PERCENT = (100, 130, 150, 200)
MEAL_BASE = {("favorite", "favorite"): 80, ("favorite", "like"): 80,
             ("favorite", "neutral"): 80, ("favorite", "dislike"): 60,
             ("like", "like"): 80, ("like", "neutral"): 60,
             ("like", "dislike"): 60, ("neutral", "neutral"): 60,
             ("neutral", "dislike"): 40, ("dislike", "dislike"): 40}
HOLIDAYS = {(1, 17), (2, 14), (3, 13), (4, 24), (5, 11), (6, 14), (7, 26),
            (8, 13), (9, 6), (10, 20), (11, 27), (12, 1)}


def gift_points(preference, rarity=0, birthday=False):
    base = 70 if birthday else {"like": 65, "neutral": 40, "dislike": 0}[preference]
    if rarity not in (0, 50, 100):
        raise ValueError("Gift rarity must be 0, 50 or 100")
    return base + (base * rarity + 99) // 100


def meal_points(first, second, renown, affinity, salvation_bonus=0):
    base = MEAL_BASE.get((first, second))
    if base is None:
        base = MEAL_BASE[(second, first)]
    dining = salvation_bonus or (150 if renown >= 9 else 130 if renown >= 5 else 100)
    return base * dining // 100 * AFFINITY_PERCENT[affinity - 1] // 100


def pair_affinity(first, second):
    return PAIR_DATA.get(tuple(sorted((first, second))), ("", 1, ()))[1]


def meal_price(date, route, discount=0):
    if date:
        when = datetime.fromisoformat(date)
        day = (when.month, when.day)
        if when.weekday() == 6 or day in HOLIDAYS or (route == "salvation" and day == (6, 6)):
            return 150
    return 300 * (100 - discount) // 100
