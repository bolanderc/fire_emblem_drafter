"""Awakening support compatibility, thresholds, and dual support bonuses."""

from itertools import combinations

from ...models.support import AwakeningSupport, SupportBonus
from .data import BY_ID, CHILDREN, gender_of


def pair(first, second):
    return tuple(sorted((first, second)))


_PLATONIC = (3, 8, 15)
_FAST = (2, 6, 10, 14)
_MEDIUM = (3, 7, 11, 16)
_NORMAL = (4, 8, 13, 18)
_FATHERS = "frederick virion stahl vaike kellam lonqu ricken gaius donnel gregor libra henry".split()
_MOTHERS = "lissa sully miriel maribelle panne cordelia nowi tharja olivia cherche".split()

# The ordinary same-gender support graph, expressed as adjacency groups.
_FRIENDS = (
    ("chrom", "frederick lissa vaike gaius"), ("lissa", "maribelle"),
    ("frederick", "henry virion"), ("virion", "libra"), ("sully", "miriel sumia"),
    ("vaike", "lonqu"), ("stahl", "donnel kellam"), ("miriel", "cherche"),
    ("sumia", "cordelia"), ("kellam", "donnel"), ("lonqu", "gregor"),
    ("ricken", "gregor henry"), ("maribelle", "olivia"), ("panne", "cordelia olivia"),
    ("libra", "gaius"), ("nowi", "cherche tharja"), ("sayri", "tiki"),
    ("anna", "tiki"), ("basilio", "flavia"),
    ("lucina", "kjelle cynthia tiki"), ("owain", "inigo brady"), ("inigo", "gerome brady"),
    ("brady", "yarne"), ("kjelle", "severa"), ("cynthia", "nah severa"),
    ("severa", "noire"), ("gerome", "laurent"), ("yarne", "laurent"), ("nah", "tiki"),
)
_FAST_PAIRS = (
    ("chrom", "sumia"), ("lissa", "vaike"), ("frederick", "maribelle"), ("virion", "cherche"),
    ("sully", "kellam"), ("stahl", "miriel"), ("ricken", "panne"), ("gaius", "tharja"),
    ("cordelia", "libra"), ("gregor", "nowi"), ("olivia", "henry"),
    ("lucina", "laurent"), ("owain", "kjelle"), ("inigo", "cynthia"), ("brady", "severa"),
    ("gerome", "nah"), ("yarne", "noire"),
)
_MEDIUM_PAIRS = (
    ("chrom", "sully"), ("chrom", "maribelle"), ("lissa", "frederick"), ("sully", "stahl"),
    ("vaike", "nowi"), ("miriel", "kellam"), ("ricken", "cherche"), ("panne", "libra"),
    ("gaius", "cordelia"), ("gregor", "olivia"), ("tharja", "henry"),
)
_OVERRIDES = {pair(*members): _FAST for members in _FAST_PAIRS}
_OVERRIDES.update({pair(*members): _MEDIUM for members in _MEDIUM_PAIRS})
_FRIEND_PAIRS = {pair(unit, partner) for unit, partners in _FRIENDS for partner in partners.split()}
_ADULT_MARRIAGES = {pair(mother, father) for mother in _MOTHERS for father in _FATHERS}
_ADULT_MARRIAGES.update(pair("sumia", unit) for unit in ("chrom", "frederick", "gaius", "henry"))
_ADULT_MARRIAGES.update(pair("chrom", unit) for unit in ("sully", "maribelle", "olivia"))


def ordinary_points(first, second, gender):
    if first == second:
        return ()
    members = pair(first, second)
    if "robin" in members:
        other = second if first == "robin" else first
        if other == "morgan":
            return ()  # Always parent and child.
        return _PLATONIC if gender_of(other, gender) == gender else _NORMAL
    if "morgan" in members:
        other = second if first == "morgan" else first
        if other not in CHILDREN:
            return ()
        morgan_gender = gender_of("morgan", gender)
        if gender_of(other, gender) != morgan_gender:
            return _NORMAL
        return _PLATONIC if other in (("owain", "yarne") if morgan_gender == "male" else ("noire", "nah")) else ()
    if members in _ADULT_MARRIAGES or (
        first in CHILDREN and second in CHILDREN and gender_of(first, gender) != gender_of(second, gender)
    ):
        return _OVERRIDES.get(members, _NORMAL)
    return _PLATONIC if members in _FRIEND_PAIRS else ()


def marriage_candidates(unit, gender, available):
    return tuple(other for other in sorted(available - {unit})
                 if len(ordinary_points(unit, other, gender)) == 4)


def dual_support_bonus(ranks):
    """Combine adjacent/paired allies' support levels (including none)."""
    weights = {"": 1, "C": 2, "B": 3, "A": 4, "S": 5}
    try:
        total = min(12, sum(weights[rank] for rank in ranks))
    except KeyError as exc:
        raise ValueError("Invalid Awakening support rank") from exc
    return SupportBonus(
        hit=0 if not total else 10 if total < 5 else 15 if total < 9 else 20,
        avoid=0 if total < 2 else 10 if total < 6 else 15 if total < 10 else 20,
        critical=0 if total < 4 else 10 if total < 8 else 15 if total < 12 else 20,
        critical_avoid=0 if total < 3 else 10 if total < 7 else 15 if total < 11 else 20,
    )


def make_support(members, points, family_conditions=(), can_marry=False):
    ranks = ("C", "B", "A", "S") if can_marry else ("C", "B", "A")
    # Family conversations unlock C on recruitment; B and A then need
    # respectively 4 and 7 further points in the nine-scaled point system.
    family_points = (0, 4, 11) if family_conditions else ()
    return AwakeningSupport(members, ("", ""), tuple(dual_support_bonus((rank,)) for rank in ranks),
                            maximum_rank=ranks[-1], point_requirements=points[:len(ranks)] or family_points,
                            family_conditions=family_conditions, ordinary_support=bool(points),
                            family_starting_rank="C" if family_conditions else "", family_point_requirements=family_points)


def catalog_supports():
    # The game-level catalog is the union of ordinary gender-dependent pairs.
    # Draft results resolve gender, family conditions and simultaneous validity.
    result = []
    for first, second in combinations(sorted(BY_ID), 2):
        points = max((ordinary_points(first, second, gender) for gender in ("male", "female")), key=len)
        if points:
            result.append(make_support((first, second), points, can_marry=len(points) == 4))
    return tuple(result)
