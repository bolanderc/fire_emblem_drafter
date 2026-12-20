"""Support bonuses shared by the Game Boy Advance games."""

from typing import Iterable, Tuple

from ..models import Character, Support, SupportBonus

# Twice the C-rank bonus, retaining half-points until the final division.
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


def build_gba_supports(
    characters: Iterable[Character], pairs: Iterable[Tuple[str, str]],
    starting_a: Iterable[Tuple[str, str]] = (),
) -> Tuple[Support, ...]:
    affinities = {character.id: character.affinity for character in characters}
    starting_pairs = {frozenset(pair) for pair in starting_a}
    supports = []
    for first, second in pairs:
        first_affinity, second_affinity = affinities[first], affinities[second]
        supports.append(Support(
            character_ids=(first, second),
            affinities=(first_affinity, second_affinity),
            bonuses=tuple(
                support_bonus(first_affinity, second_affinity, rank)
                for rank in ("C", "B", "A")
            ),
            starting_rank="A" if frozenset((first, second)) in starting_pairs else "",
        ))
    return tuple(supports)
