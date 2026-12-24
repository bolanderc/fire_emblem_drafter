"""Directional Echoes supports, including fixed bonuses and optional DLC ranks."""

from dataclasses import dataclass, replace
from typing import Optional, Tuple

from ...models import Support, SupportBonus
from .support_data import SUPPORT_ROWS


DLC_MAPS = {"Outpost Rescue": "dlc:outpost-rescue", "Siege of Zofia Castle": "dlc:siege-zofia-castle",
            "Flight from the Ruins": "dlc:flight-from-ruins"}


@dataclass(frozen=True)
class ValentiaSupport(Support):
    """The first named character receives the directional bonuses."""

    innate_bonus: Optional[SupportBonus] = None
    point_requirements: Tuple[int, ...] = ()
    unlock_acts: Tuple[int, ...] = ()
    dlc_chapter_id: str = ""

    def bonus(self, rank: str) -> SupportBonus:
        rank = rank.upper()
        if rank in ("NONE", ""):
            return self.innate_bonus or SupportBonus()
        if rank not in ("C", "B", "A") or not self.point_requirements:
            raise ValueError("No such ranked support")
        return super().bonus(rank)


def _bonus(values):
    hit, critical, avoid, critical_avoid = values
    return SupportBonus(hit=hit, critical=critical, avoid=avoid, critical_avoid=critical_avoid)


def catalog_supports():
    return tuple(ValentiaSupport(
        (unit, partner), ("", ""), tuple(_bonus(rank[0]) for rank in ranks),
        directional=True, starting_points=1 if ranks else 0,
        innate_bonus=_bonus(innate) if innate is not None else None,
        point_requirements=tuple(rank[1] for rank in ranks),
        unlock_acts=tuple(rank[2] for rank in ranks), dlc_chapter_id=DLC_MAPS.get(dlc, ""),
    ) for unit, partner, innate, ranks, dlc in SUPPORT_ROWS)


def drafted_supports(supports, selected, armies, options):
    result = []
    for support in supports:
        first, second = support.character_ids
        if not {first, second} <= selected:
            continue
        if support.dlc_chapter_id and not options.include_dlc_supports:
            support = replace(support, bonuses=(), point_requirements=(), unlock_acts=(),
                              dlc_chapter_id="", starting_points=0)
        if not support.point_requirements and support.innate_bonus is None:
            continue
        same_army = armies[first] == armies[second]
        if options.campaign == "act6" or options.include_postlude or same_army:
            maximum = "A" if support.point_requirements else ""
        else:
            # The final battle is the first shared battle; even with maximum
            # point gain only the initial rank could be reached.
            maximum = "C" if support.point_requirements and support.point_requirements[0] <= 21 else ""
        result.append(replace(support, maximum_rank=maximum))
    return tuple(result)
