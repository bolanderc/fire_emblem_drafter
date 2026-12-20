"""Radiant Dawn buddy affinity bonuses and default bonds."""

from itertools import combinations

from ...models import InnateSupport, Support, SupportBonus
from ..fe9.supports import AFFINITY_BONUSES as FE9_AFFINITY_BONUSES

# Twice the C-rank bonuses; Heaven and Earth are stronger in FE10.
AFFINITY_BONUSES = dict(FE9_AFFINITY_BONUSES, heaven=(0, 0, 18, 0), earth=(0, 0, 0, 15))


def support_bonus(first, second, rank):
    rank = rank.upper()
    if rank not in ("C", "B", "A"):
        raise ValueError("Support rank must be C, B or A")
    multiplier = ("C", "B", "A").index(rank) + 1
    try:
        left = AFFINITY_BONUSES[first.lower()]
        right = AFFINITY_BONUSES[second.lower()]
    except KeyError as error:
        raise ValueError(f"Unknown affinity: {error.args[0]}") from error
    return SupportBonus(*(((a + b) * multiplier + 1) // 2 for a, b in zip(left, right)))


def build_supports(characters):
    buddies = tuple(c for c in characters if c.support_partner_ids)
    return tuple(
        Support(
            (first.id, second.id), (first.affinity, second.affinity),
            tuple(support_bonus(first.affinity, second.affinity, rank) for rank in ("C", "B", "A")),
            starting_rank="A" if {first.id, second.id} == {"micaiah", "sothe"} else "",
        )
        for first, second in combinations(buddies, 2)
    )


_BOND_PAIRS = (
    ("micaiah", "sothe", 10),
    ("meg", "brom", 10),
    ("jill", "mist", 5),
    ("jill", "haar", 5),
    ("tormod", "muarim", 10),
    ("nailah", "rafiel", 10),
    ("rafiel", "tibarn", 10),
    ("elincia", "geoffrey", 10),
    ("elincia", "lucia", 10),
    ("elincia", "renning", 10),
    ("marcia", "makalov", 5),
    ("leanne", "naesala", 10),
    ("leanne", "tibarn", 5),
    ("leanne", "nealuchi", 5),
    ("nealuchi", "naesala", 10),
    ("lucia", "geoffrey", 5),
    ("mordecai", "lethe", 5),
    ("lethe", "lyre", 10),
    ("geoffrey", "bastian", 10),
    ("geoffrey", "kieran", 5),
    ("ike", "mist", 10),
    ("ike", "titania", 5),
    ("ike", "soren", 5),
    ("ike", "ranulf", 5),
    ("titania", "rhys", 5),
    ("titania", "mist", 5),
    ("mist", "boyd", 5),
    ("rolf", "oscar", 10),
    ("rolf", "boyd", 10),
    ("rolf", "shinon", 5),
    ("boyd", "oscar", 10),
    ("shinon", "gatrie", 5),
    ("reyson", "tibarn", 10),
    ("reyson", "naesala", 5),
    ("reyson", "ulki", 5),
    ("reyson", "janaff", 5),
    ("janaff", "ulki", 5),
    ("sigrun", "sanaki", 5),
    ("sigrun", "tanith", 5),
    ("skrimir", "caineghis", 10),
    ("sanaki", "lehran", 10),
    ("caineghis", "giffca", 5),
    ("ena", "nasir", 10),
)


def bond(first, second, bonus):
    return InnateSupport((first, second), critical_bonus=bonus, critical_avoid_bonus=bonus)


INNATE_SUPPORTS = tuple(bond(*pair) for pair in _BOND_PAIRS)
