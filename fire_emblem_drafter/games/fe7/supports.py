"""FE7 support compatibility and affinity bonuses."""

from typing import Iterable, Tuple

from ...models import Character, Support, SupportBonus

# Each compatible pairing is listed once. Source: Serenes Forest support table.
_PARTNERS = (
    ("eliwood", "hector lyn ninian marcus lowen harken fiora"),
    ("lowen", "marcus isadora harken rebecca"),
    ("marcus", "merlinus isadora harken"),
    ("rebecca", "wil sain dart louise raven nino"),
    ("dorcas", "bartre geitz oswin vaida farina"),
    ("bartre", "raven canas karla renault"),
    ("hector", "lyn oswin matthew florina serra farina"),
    ("oswin", "matthew serra priscilla"),
    ("serra", "matthew florina sain lucius erk"),
    ("matthew", "jaffar guy legault"),
    ("guy", "rath karel priscilla louise"),
    ("merlinus", "nino vaida"),
    ("erk", "louise nino pent priscilla"),
    ("priscilla", "raven lucius sain heath"),
    ("lyn", "florina rath kent wil wallace"),
    ("wil", "rath dart wallace raven"),
    ("kent", "sain fiora farina wallace heath"),
    ("sain", "fiora louise isadora"),
    ("florina", "farina fiora ninian nino"),
    ("raven", "lucius"),
    ("lucius", "renault karel"),
    ("canas", "pent nino renault vaida"),
    ("dart", "farina geitz karel"),
    ("fiora", "farina pent geitz"),
    ("legault", "nino isadora jaffar heath"),
    ("ninian", "hawkeye"),
    ("isadora", "harken geitz renault"),
    ("heath", "vaida louise"),
    ("hawkeye", "pent louise"),
    ("geitz", "karel"),
    ("wallace", "renault vaida"),
    ("farina", "karla"),
    ("pent", "louise"),
    ("karel", "karla"),
    ("harken", "vaida"),
    ("nino", "jaffar"),
    ("vaida", "karla"),
)

SUPPORT_PAIRS = tuple(
    (character, partner)
    for character, partners in _PARTNERS
    for partner in partners.split()
)

# Twice the C-rank bonus, so half-points are retained until the final division.
# Order: attack, defense, hit, avoid, critical, critical avoid.
AFFINITY_BONUSES = {
    "fire": (1, 0, 5, 5, 5, 0),
    "thunder": (0, 1, 0, 5, 5, 5),
    "wind": (1, 0, 5, 0, 5, 5),
    "ice": (0, 1, 5, 5, 0, 5),
    "dark": (0, 0, 5, 5, 5, 5),
    "light": (1, 1, 5, 0, 5, 0),
    "anima": (1, 1, 0, 5, 0, 5),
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


def build_supports(characters: Iterable[Character]) -> Tuple[Support, ...]:
    affinities = {character.id: character.affinity for character in characters}
    supports = []
    for first, second in SUPPORT_PAIRS:
        first_affinity, second_affinity = affinities[first], affinities[second]
        supports.append(Support(
            character_ids=(first, second),
            affinities=(first_affinity, second_affinity),
            bonuses=tuple(
                support_bonus(first_affinity, second_affinity, rank)
                for rank in ("C", "B", "A")
            ),
            starting_rank="A" if {first, second} == {"pent", "louise"} else "",
        ))
    return tuple(supports)
