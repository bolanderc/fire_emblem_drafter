"""Tellius support affinities, chapter thresholds and innate bonds."""

from typing import Iterable, Tuple

from ...models import Character, InnateSupport, Support, SupportBonus

# Twice the C-rank bonus: attack, defense, hit and avoid.
AFFINITY_BONUSES = {
    "fire": (1, 0, 5, 0),
    "thunder": (0, 1, 0, 5),
    "wind": (0, 0, 5, 5),
    "water": (1, 1, 0, 0),
    "dark": (1, 0, 0, 5),
    "light": (0, 1, 5, 0),
    "heaven": (0, 0, 10, 0),
    "earth": (0, 0, 0, 10),
}


def support_bonus(first: str, second: str, rank: str) -> SupportBonus:
    rank = rank.upper()
    if rank not in ("C", "B", "A"):
        raise ValueError("Support rank must be C, B or A")
    multiplier = ("C", "B", "A").index(rank) + 1
    try:
        first_bonus = AFFINITY_BONUSES[first.lower()]
        second_bonus = AFFINITY_BONUSES[second.lower()]
    except KeyError as error:
        raise ValueError(f"Unknown affinity: {error.args[0]}") from error
    return SupportBonus(*(
        (left + right) * multiplier // 2
        for left, right in zip(first_bonus, second_bonus)
    ))


# C, B and A cumulative shared chapter deployment thresholds.
SUPPORT_PAIRS = (
    ("mia", "rhys", (4, 8, 12)),
    ("ilyana", "mia", (4, 8, 12)),
    ("largo", "mia", (1, 2, 3)),
    ("gatrie", "ilyana", (4, 8, 12)),
    ("ilyana", "mordecai", (2, 5, 8)),
    ("ilyana", "zihark", (4, 9, 14)),
    ("ilyana", "lucia", (1, 2, 3)),
    ("gatrie", "marcia", (3, 7, 10)),
    ("marcia", "rolf", (2, 5, 8)),
    ("kieran", "marcia", (3, 7, 11)),
    ("marcia", "tanith", (1, 5, 9)),
    ("mist", "titania", (3, 6, 9)),
    ("boyd", "mist", (6, 10, 17)),
    ("mist", "rolf", (1, 3, 7)),
    ("mist", "mordecai", (3, 6, 9)),
    ("jill", "mist", (1, 3, 5)),
    ("rhys", "rolf", (3, 6, 9)),
    ("rolf", "shinon", (0, 2, 4)),
    ("rolf", "tauroneo", (1, 3, 5)),
    ("ike", "lethe", (4, 9, 14)),
    ("jill", "lethe", (2, 4, 10)),
    ("lethe", "muarim", (3, 6, 9)),
    ("lethe", "ranulf", (1, 2, 3)),
    ("mordecai", "stefan", (2, 4, 11)),
    ("mordecai", "ulki", (3, 5, 7)),
    ("mordecai", "ranulf", (1, 2, 3)),
    ("bastian", "volke", (0, 1, 2)),
    ("kieran", "oscar", (2, 5, 8)),
    ("kieran", "rhys", (3, 6, 9)),
    ("boyd", "brom", (4, 8, 11)),
    ("brom", "nephenee", (4, 8, 11)),
    ("brom", "zihark", (3, 6, 9)),
    ("devdan", "nephenee", (2, 5, 8)),
    ("calill", "nephenee", (1, 3, 5)),
    ("muarim", "zihark", (3, 6, 9)),
    ("astrid", "sothe", (3, 7, 11)),
    ("sothe", "tormod", (3, 6, 9)),
    ("haar", "jill", (1, 2, 4)),
    ("astrid", "gatrie", (3, 6, 11)),
    ("astrid", "makalov", (3, 6, 10)),
    ("haar", "makalov", (1, 3, 5)),
    ("bastian", "makalov", (1, 3, 4)),
    ("soren", "stefan", (4, 9, 12)),
    ("devdan", "tormod", (1, 4, 7)),
    ("reyson", "tormod", (1, 3, 5)),
    ("calill", "tormod", (2, 4, 6)),
    ("largo", "muarim", (1, 2, 3)),
    ("devdan", "largo", (1, 2, 3)),
    ("ike", "reyson", (5, 8, 11)),
    ("reyson", "tanith", (2, 6, 11)),
    ("boyd", "ulki", (2, 5, 8)),
    ("rhys", "ulki", (4, 7, 10)),
    ("janaff", "oscar", (3, 6, 8)),
    ("janaff", "shinon", (1, 4, 8)),
    ("janaff", "lucia", (1, 2, 3)),
    ("oscar", "tanith", (3, 6, 9)),
    ("calill", "geoffrey", (1, 2, 3)),
    ("largo", "tauroneo", (1, 2, 3)),
    ("ike", "ranulf", (1, 2, 3)),
    ("bastian", "lucia", (0, 2, 3)),
    ("elincia", "geoffrey", (1, 2, 2)),
    ("elincia", "ike", (1, 1, 2)),
    ("ike", "titania", (8, 11, 26)),
    ("ike", "oscar", (5, 8, 11)),
    ("ike", "soren", (5, 12, 19)),
    ("boyd", "titania", (7, 15, 20)),
    ("rhys", "titania", (5, 8, 11)),
    ("gatrie", "shinon", (3, 8, 10)),
)


def build_supports(characters: Iterable[Character]) -> Tuple[Support, ...]:
    affinities = {character.id: character.affinity for character in characters}
    return tuple(
        Support(
            (first, second), (affinities[first], affinities[second]),
            tuple(support_bonus(affinities[first], affinities[second], rank)
                  for rank in ("C", "B", "A")),
            chapter_requirements=requirements,
        )
        for first, second, requirements in SUPPORT_PAIRS
    )


INNATE_SUPPORTS = (
    InnateSupport(("oscar", "boyd"), critical_bonus=10),
    InnateSupport(("oscar", "rolf"), critical_bonus=10),
    InnateSupport(("boyd", "rolf"), critical_bonus=10),
    InnateSupport(("ike", "mist"), critical_bonus=10),
    InnateSupport(("lethe", "mordecai"), critical_bonus=5),
    InnateSupport(("marcia", "makalov"), critical_bonus=5),
    InnateSupport(("tormod", "muarim"), critical_bonus=10),
    InnateSupport(("reyson", "ulki"), critical_bonus=5),
    InnateSupport(("reyson", "janaff"), critical_bonus=5),
    InnateSupport(("ulki", "janaff"), critical_bonus=5),
    InnateSupport(("rolf", "shinon"), critical_bonus=5),
    InnateSupport(("kieran", "geoffrey"), critical_bonus=5),
    InnateSupport(("lucia", "geoffrey"), critical_bonus=5),
    InnateSupport(("bastian", "geoffrey"), critical_bonus=10),
    InnateSupport(("calill", "largo"), critical_bonus=10),
    InnateSupport(("lucia", "elincia"), critical_bonus=10),
    InnateSupport(("reyson", "tibarn"), critical_bonus=10),
    InnateSupport(("reyson", "naesala"), critical_bonus=5),
    InnateSupport(("jill", "shiharam"), critical_bonus=10, campaigns=("trial-maps",)),
    InnateSupport(("ike", "soren"), critical_immunity=True),
    InnateSupport(("tanith", "marcia"), critical_immunity=True),
    InnateSupport(("geoffrey", "kieran"), critical_immunity=True),
    InnateSupport(("elincia", "ike"), critical_immunity=True),
    InnateSupport(("elincia", "kieran"), critical_immunity=True),
    InnateSupport(("elincia", "lucia"), critical_immunity=True),
    InnateSupport(("elincia", "bastian"), critical_immunity=True),
    InnateSupport(("elincia", "geoffrey"), critical_immunity=True),
    InnateSupport(("tibarn", "ulki"), critical_immunity=True),
    InnateSupport(("tibarn", "janaff"), critical_immunity=True),
    InnateSupport(("ashnard", "petrine"), critical_immunity=True, campaigns=("trial-maps",)),
)
