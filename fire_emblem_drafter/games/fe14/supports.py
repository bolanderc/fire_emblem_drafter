"""Directional Attack Stance and Guard Stance bonuses."""

from dataclasses import dataclass
from itertools import combinations
from typing import Tuple

from ...models import Support, SupportBonus
from .data import CAMPAIGNS, CHILDREN, FIXED_PARENT, NAMES, RECRUITMENT
from .relationships import FamilySolver, female, friendship_allowed, marriage_allowed, ordinary_support, pair, point_requirements
from .support_data import ATTACK_INCREMENTS, CLASS_GUARD, GUARD_INCREMENTS


# The default avatar bonus profile uses Robust (HP) and Unlucky (Luck).
ATTACK_INCREMENTS["corrin"] = ((10, 0, 0, 0), (0, 5, 0, 0), (0, 0, 3, 0),
                              (5, 0, 0, 0), (5, 0, 3, 0))
GUARD_INCREMENTS["corrin"] = ((0, 0, 0, 0, 0, 0, 1, 0), (0, 0, 0, 0, 0, 1, 0, 0),
                             (0, 0, 0, 1, 0, 0, 0, 0), (0, 0, 0, 0, 0, 1, 1, 0))
CLASS_GUARD.update({
    "dread-fighter": (2, 0, 0, 2, 0, 0, 4, 0),
    "dark-falcon": (0, 3, 0, 3, 0, 0, 0, 1),
    "ballistician": (3, 0, 1, 0, 2, 1, 1, 0),
    "witch": (0, 5, 0, 3, 0, 0, 0, 0),
    "lodestar": (2, 0, 0, 3, 3, 0, 0, 0),
    "great-lord": (0, 0, 0, 4, 4, 0, 0, 0),
    "vanguard": (5, 0, 0, 0, 0, 3, 0, 0),
    "grandmaster": (2, 2, 2, 2, 0, 0, 0, 0),
})


def cumulative(increments):
    return tuple(tuple(sum(row[i] for row in increments[:rank + 1])
                       for i in range(len(increments[0]))) for rank in range(len(increments)))


def attack_bonus(values):
    return SupportBonus(hit=values[0], avoid=values[1], critical=values[2], critical_avoid=values[3])


@dataclass(frozen=True)
class FatesBonusChoice:
    marriages: Tuple[Tuple[str, str], ...]
    attack_bonuses: Tuple[SupportBonus, ...]
    guard_bonuses: Tuple[Tuple[int, ...], ...]


@dataclass(frozen=True)
class FatesSupport(Support):
    point_requirements: Tuple[int, ...] = ()
    friendship_rank: str = ""
    family_conditions: Tuple[Tuple[Tuple[str, str], ...], ...] = ()
    ordinary_support: bool = True
    family_starting_rank: str = "C"
    family_point_requirements: Tuple[int, ...] = ()
    bonus_choices: Tuple[FatesBonusChoice, ...] = ()

    def guard_bonus(self, class_id, rank, choice_index=0):
        """Return the class and support contribution of the second character."""
        rank = rank.upper()
        rank_index = ("C", "B", "A", "S").index("A" if rank == "A+" else rank)
        if rank_index >= len(self.point_requirements) and rank == "S":
            raise ValueError("This pairing cannot reach S support")
        return tuple(a + b for a, b in zip(CLASS_GUARD[class_id],
                                           self.bonus_choices[choice_index].guard_bonuses[rank_index]))

    def bonus(self, rank, choice_index=0):
        rank = "A" if rank.upper() == "A+" else rank.upper()
        index = ("C", "B", "A", "S").index(rank)
        if index >= len(self.bonuses):
            raise ValueError("This pairing cannot reach that rank")
        return self.bonus_choices[choice_index].attack_bonuses[index]


def bonus_options(unit, gender, access, query):
    if unit not in CHILDREN:
        attack = ATTACK_INCREMENTS[unit]
        guard = GUARD_INCREMENTS[unit]
        return (((), attack, guard),)
    result = set()
    for _, marriages in access.variants(unit):
        if query(marriages, recruit=(unit,)) is None:
            continue
        parents = next(marriage for marriage in marriages if FIXED_PARENT[unit] in marriage
                       and (unit != "kana" or "corrin" in marriage))
        father, mother = sorted(parents, key=lambda parent: female(parent, gender))
        def increments(parent):
            if parent not in CHILDREN:
                return ATTACK_INCREMENTS[parent], GUARD_INCREMENTS[parent]
            grandparents = next(marriage for marriage in marriages if FIXED_PARENT[parent] in marriage)
            granddad, grandma = sorted(grandparents, key=lambda member: female(member, gender))
            return inherited(ATTACK_INCREMENTS[granddad], ATTACK_INCREMENTS[grandma],
                             GUARD_INCREMENTS[granddad], GUARD_INCREMENTS[grandma])
        paternal_attack, paternal_guard = increments(father)
        maternal_attack, maternal_guard = increments(mother)
        attack, guard = inherited(paternal_attack, maternal_attack, paternal_guard, maternal_guard)
        result.add((marriages, tuple(tuple(row) for row in attack), tuple(tuple(row) for row in guard)))
    return tuple(sorted(result))


def inherited(paternal_attack, maternal_attack, paternal_guard, maternal_guard):
    return ((tuple((10, 0, 0, 0)), maternal_attack[1], paternal_attack[2],
             maternal_attack[3], paternal_attack[4]),
            (paternal_guard[0], maternal_guard[1], paternal_guard[2], maternal_guard[3]))


def support_pool(campaign, gender, selected, choices, access, query):
    result = []
    bonuses = {unit: bonus_options(unit, gender, access, query) for unit in sorted(selected)}
    for first, second in combinations(sorted(selected), 2):
        ordinary = ordinary_support(campaign, gender, first, second)
        family = set()
        for child, other in ((first, second), (second, first)):
            family.update(choice.parent_ids for choice in choices.get(child, ()) if other in choice.parent_ids)
        if first in CHILDREN and second in CHILDREN:
            family.update({choice.parent_ids for choice in choices.get(first, ())}
                          & {choice.parent_ids for choice in choices.get(second, ())})
        if not ordinary and not family:
            continue
        if ordinary and family and query(forbidden=tuple(sorted(family))) is None:
            ordinary = False
        can_marry = (marriage_allowed(campaign, gender, first, second)
                     and query((pair(first, second),)) is not None)
        for lead, supporter in ((first, second), (second, first)):
            can_friend = (friendship_allowed(campaign, gender, lead, supporter)
                          and query(friendships=((lead, supporter),)) is not None)
            points = point_requirements(campaign, gender, lead, supporter, can_marry) if ordinary else (0, 4, 8)
            variants = tuple(FatesBonusChoice(marriages, tuple(attack_bonus(row) for row in cumulative(attack)[1:]),
                                             cumulative(guard))
                             for marriages, attack, guard in bonuses[supporter])
            default = variants[0].attack_bonuses if variants else ()
            result.append(FatesSupport((lead, supporter), ("", ""), default if can_marry else default[:3],
                                       starting_rank="C" if family and not ordinary else "",
                                       directional=True, maximum_rank="S" if can_marry else
                                       "A+" if can_friend and lead != "corrin" else "A",
                                       point_requirements=points,
                                       friendship_rank=("A" if lead == "corrin" else "A+") if can_friend else "",
                                       family_conditions=tuple((marriage,) for marriage in sorted(family)),
                                       ordinary_support=ordinary,
                                       family_point_requirements=(0, 4, 8) if family else (),
                                       bonus_choices=variants))
    return tuple(result)


def catalog_supports():
    pairs = set()
    for campaign in CAMPAIGNS:
        available = set(RECRUITMENT[campaign])
        for gender in ("male", "female"):
            solver = FamilySolver(campaign, gender, available, set(), available, len(available), "any")
            families = {child: set(solver.candidates(child)) for child in CHILDREN & available}
            for first, second in combinations(sorted(available), 2):
                if (ordinary_support(campaign, gender, first, second)
                        or any(second in parents for parents in families.get(first, ()))
                        or any(first in parents for parents in families.get(second, ()))
                        or families.get(first, set()) & families.get(second, set())):
                    pairs.add((first, second))
    return tuple(Support(members, ("", ""), ()) for members in sorted(pairs))
