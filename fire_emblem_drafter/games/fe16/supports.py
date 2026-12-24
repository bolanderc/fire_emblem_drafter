"""Linked attacks, gambits and adjutant effects in the updated main game."""

from dataclasses import dataclass, replace
from typing import Tuple

from ...models import Support, SupportBonus
from .data import CINDERED, WAR_MAPS
from .support_data import SUPPORT_DATA

POINTS = {"C": 101, "C+": 201, "B": 301, "B+": 451, "A": 601, "A+": 801}
MIGHT_PAIRS = {frozenset(pair.split()) for pair in (
    "byleth edelgard", "byleth dimitri", "byleth claude", "byleth flayn", "byleth yuri", "edelgard hubert",
    "dimitri dedue", "claude hilda", "annette mercedes", "annette gilbert", "felix ingrid", "sylvain felix",
    "sylvain ingrid", "dorothea manuela", "seteth flayn", "ferdinand lorenz", "raphael ignatz",
    "catherine shamir", "alois leonie", "mercedes jeritza", "hilda balthus",
)}


@dataclass(frozen=True)
class ThreeHousesSupportRank:
    rank: str
    points: int
    earliest_chapter: int
    latest_chapter: int
    required_paralogue_id: str = ""


@dataclass(frozen=True)
class ThreeHousesAdjutantBonus:
    follow_up_percent: int = 0
    damage_reduction_percent: int = 0
    heals_per_battle: int = 0


@dataclass(frozen=True)
class ThreeHousesSupport(Support):
    ranks: Tuple[ThreeHousesSupportRank, ...] = ()
    special_might: bool = False
    s_support_genders: Tuple[str, ...] = ()

    def _level(self, rank):
        rank = rank.upper()
        if rank in ("", "NONE"):
            return 0
        if rank not in {row.rank for row in self.ranks}:
            raise ValueError(f"Support rank {rank} is unavailable for {self.character_ids}")
        return {"C": 1, "B": 2, "A": 3}[rank[0]]

    def bonus(self, rank: str) -> SupportBonus:
        level = self._level(rank)
        return linked_bonus(level, self.special_might)

    def gambit_bonus(self, rank: str) -> SupportBonus:
        level = self._level(rank) + 1
        return SupportBonus(attack=level, hit=5 * level)

    def adjutant_bonus(self, rank: str, adjutant_type: str) -> ThreeHousesAdjutantBonus:
        level = self._level(rank) + 1
        if adjutant_type == "attack":
            return ThreeHousesAdjutantBonus(follow_up_percent=10 * level)
        if adjutant_type == "guard":
            return ThreeHousesAdjutantBonus(damage_reduction_percent=10 * level)
        if adjutant_type == "heal":
            return ThreeHousesAdjutantBonus(heals_per_battle=level)
        raise ValueError(f"Invalid adjutant type: {adjutant_type}")


def linked_bonus(level, special):
    hit_avoid = (3, 5, 7, 10)[level]
    return SupportBonus(attack=level if special else 0, hit=hit_avoid, avoid=hit_avoid)


def catalog_supports():
    return tuple(ThreeHousesSupport(pair, ("", ""), tuple(linked_bonus(level, frozenset(pair) in MIGHT_PAIRS)
                  for level in (1, 2, 3)), special_might=frozenset(pair) in MIGHT_PAIRS, s_support_genders=genders,
                  ranks=tuple(ThreeHousesSupportRank(rank, POINTS[rank], min(w[1] for w in windows), max(w[2] for w in windows), prereq)
                              for rank, windows, prereq in ranks))
                 for pair, ranks, genders in SUPPORT_DATA)


def drafted_supports(game, campaign, selected, recruits, gender):
    by_pair = {pair: (ranks, genders) for pair, ranks, genders in SUPPORT_DATA}
    result, s_partners = [], []
    for support in game.supports:
        pair = support.character_ids
        if not set(pair) <= (selected | {"byleth"}):
            continue
        if campaign == CINDERED:
            # Side story uses fixed classes and has no support conversations.
            if set(pair) <= selected:
                result.append(replace(support, ranks=(), maximum_rank="", s_support_genders=()))
            continue
        ranks, genders = by_pair[pair]
        first = max(recruits[unit].earliest_chapter for unit in pair)
        last = len(WAR_MAPS[campaign]) + 12
        # Conversation progression is consecutive, so a missed prerequisite
        # can also make later ranks unavailable. Deliberate grinding is assumed.
        attainable = []
        for rank, windows, prereq in ranks:
            window = next(((start, end) for route, start, end in windows if route == campaign), None)
            if window is None:
                break
            start, end = window
            first = max(first, start)
            if prereq:
                first = max(first, 9)
            for unit in pair:
                return_chapter = recruits[unit].return_chapter
                if return_chapter is not None and 13 <= first <= return_chapter:
                    first = return_chapter + 1
            if first > min(last, end):
                break
            attainable.append(ThreeHousesSupportRank(rank, POINTS[rank], first, min(last, end), prereq))
        maximum = attainable[-1].rank if attainable else ""
        if "byleth" in pair and gender in genders and maximum.startswith("A"):
            s_partners.append(next(unit for unit in pair if unit != "byleth"))
        if set(pair) <= selected:
            result.append(replace(support, ranks=tuple(attainable), maximum_rank=maximum,
                                  s_support_genders=genders if maximum.startswith("A") else ()))
    return tuple(result), tuple(sorted(s_partners))
