"""Support conversations and class-dependent adjacent combat bonuses."""

import re
from dataclasses import dataclass, replace
from itertools import combinations
from typing import Tuple
from ...models import Support, SupportBonus
from .data import CHARACTERS
from .support_data import SUPPORTS, SUPPORT_TYPES, CONDITIONS


@dataclass(frozen=True)
class FortuneCombatBonus:
    physical_attack: int = 0
    magical_attack: int = 0
    physical_defense: int = 0
    magical_defense: int = 0
    attack_speed: int = 0
    hit: int = 0
    avoid: int = 0
    critical: int = 0
    critical_avoid: int = 0


STATS = {"Phys Atk": "physical_attack", "Mag Atk": "magical_attack", "Phys Def": "physical_defense",
         "Mag Def": "magical_defense", "Atk Spd": "attack_speed", "Hit": "hit", "Avoid": "avoid",
         "Crit": "critical", "Dodge": "critical_avoid"}
PAIR_DATA = {pair: (bonus, affinity, ranks) for pair, bonus, affinity, ranks in SUPPORTS}


def parse_bonus(text):
    return FortuneCombatBonus(**{STATS[k]: int(v) for k, v in re.findall(r"(Phys Atk|Mag Atk|Phys Def|Mag Def|Atk Spd|Hit|Avoid|Crit|Dodge) \+(\d+)", text)})


@dataclass(frozen=True)
class FortuneSupport(Support):
    affinity: int = 1
    conversation_ranks: Tuple[str, ...] = ()
    pair_bonus: FortuneCombatBonus = FortuneCombatBonus()
    support_types: Tuple[str, str] = ("", "")
    point_requirements: Tuple[int, ...] = (400, 1400, 2400, 3200)
    conversation_conditions: Tuple[Tuple[str, str, str, str], ...] = ()

    def combat_bonus(self, partner_id, level):
        if partner_id not in self.character_ids or level not in (1, 2, 3, 4, 5):
            raise ValueError("A partner on this support and a level from 1 through 5 are required")
        if level == 1:
            return FortuneCombatBonus()
        role = self.support_types[self.character_ids.index(partner_id)]
        class_bonus = parse_bonus(SUPPORT_TYPES.get(role, ("",) * 4)[level - 2])
        return FortuneCombatBonus(**{key: value + getattr(class_bonus, key) for key, value in vars(self.pair_bonus).items()})


def catalog_supports():
    # Every ordinary pair can form a combat bond, but only some have
    # conversations or an additional pair-specific bonus.
    units = sorted(set(CHARACTERS) - {"anna"})
    result = []
    for pair in combinations(units, 2):
        bonus, affinity, ranks = PAIR_DATA.get(pair, ("", 1, ()))
        conditions = tuple((rank, route, when, extra) for p, rank, route, when, extra in CONDITIONS if p == pair)
        result.append(FortuneSupport(pair, ("", ""), (SupportBonus(),) * 3,
                                      maximum_rank=ranks[-1] if ranks else "", affinity=affinity,
                                      conversation_ranks=ranks, pair_bonus=parse_bonus(bonus),
                                      conversation_conditions=conditions))
    return tuple(result)


def attainable_ranks(support, campaign, selected, recruited_chapters=None):
    ranks = []
    salvation = campaign == "salvation"
    for rank in support.conversation_ranks:
        if ("eshmel" in support.character_ids or rank == "S") and not salvation:
            continue
        legal = True
        for condition_rank, route, when, extra in support.conversation_conditions:
            if condition_rank != rank:
                continue
            if salvation:
                if "Part 1 only" in when or "Parts 1 and 2" in when or "through Part 2" in when or "Part 2 only" in when or "Part 1 Chapters" in when:
                    legal = False
            else:
                if "Part 1 only" in when and recruited_chapters and max(recruited_chapters.get(unit, 0) for unit in support.character_ids) > 12:
                    legal = False
                if "Part 3" in when:
                    legal = False
                restricted = {name for name in ("Cai", "Dietrich", "Theodora", "Leda") if name in route}
                if restricted and campaign.title() not in restricted and "except" not in route:
                    legal = False
                if "except" in route and campaign.title() in restricted:
                    legal = False
                cutoff = re.search(r"Part 1 Chapters \d+[–-](\d+)", when)
                if cutoff and recruited_chapters and max(recruited_chapters.get(unit, 0) for unit in support.character_ids) > int(cutoff[1]):
                    legal = False
            # Third-unit requirements must be satisfiable in the draft.
            for unit in ("mu", "bertrand", "leda", "dietrich"):
                if unit.capitalize() + " present" in extra and unit not in selected:
                    legal = False
        if legal:
            ranks.append(rank)
        else:
            break
    return tuple(ranks)


def result_supports(game, campaign, selected, paths, recruited_chapters):
    role_by_unit = {path.character_id: path.support_type for path in paths}
    results = []
    for support in game.supports:
        if not set(support.character_ids) <= selected:
            continue
        ranks = attainable_ranks(support, campaign, selected, recruited_chapters)
        results.append(replace(support, conversation_ranks=ranks,
                               maximum_rank=ranks[-1] if ranks else "",
                               support_types=tuple(role_by_unit.get(unit, "") for unit in support.character_ids)))
    return tuple(results)
