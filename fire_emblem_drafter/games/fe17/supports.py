"""Directional adjacency bonuses and per-rank support point requirements."""

from dataclasses import dataclass
from typing import Tuple

from ...models import Support, SupportBonus
from .data import ROSTER
from .support_data import SUPPORT_DATA

# Each row is hit, avoid, critical and critical avoid from C through S.
BONUSES = {
    "balanced": ((10, 5, 0, 0), (10, 5, 3, 0), (10, 5, 3, 5), (10, 5, 6, 5)),
    "hit": ((15, 0, 0, 0), (15, 5, 0, 0), (20, 5, 0, 0), (30, 5, 0, 0)),
    "critical": ((10, 0, 3, 0), (10, 0, 3, 5), (10, 0, 6, 5), (10, 0, 12, 5)),
    "avoid": ((10, 5, 0, 0), (10, 5, 3, 0), (10, 10, 3, 0), (10, 20, 3, 0)),
    "dodge": ((10, 0, 0, 5), (15, 0, 0, 5), (15, 0, 0, 10), (15, 0, 0, 20)),
    "default": ((10, 0, 0, 0),) * 4,
}
CATEGORIES = {row[0]: row[6] for row in ROSTER}


@dataclass(frozen=True)
class EngageSupport(Support):
    """The first character provides the bonus to the second character."""

    point_requirements: Tuple[int, ...] = ()
    pact_ring_required: bool = False


def catalog_supports():
    results = []
    for pair, thresholds in SUPPORT_DATA:
        for first, second in (pair, pair[::-1]):
            pact = "alear" in pair
            bonuses = tuple(SupportBonus(hit=hit, avoid=avoid, critical=crit, critical_avoid=dodge)
                            for hit, avoid, crit, dodge in BONUSES[CATEGORIES[first]][:4 if pact else 3])
            results.append(EngageSupport((first, second), (CATEGORIES[first], CATEGORIES[second]),
                                         bonuses, directional=True, starting_points=1, maximum_rank="S" if pact else "A",
                                         point_requirements=thresholds, pact_ring_required=pact))
    return tuple(results)
