"""Route-aware legal relationships and a jointly extendable family solver."""

from dataclasses import dataclass
from functools import lru_cache

from ...drafting.matching import distinct_partners_possible
from .data import CHILDREN, FEMALE, FIXED_PARENT, RECRUITMENT
from .support_data import EXTRA_SUPPORTS, FAST_SUPPORTS


HOSHIDAN_FATHERS = frozenset("ryoma takumi saizo kaden hinata azama subaki hayato".split())
NOHRIAN_FATHERS = frozenset("xander leo benny keaton arthur odin laslow niles".split())
COMMON_FATHERS = frozenset("jakob silas kaze".split())
HOSHIDAN_MOTHERS = frozenset("hinoka sakura rinkah orochi kagero hana setsuna oboro".split())
NOHRIAN_MOTHERS = frozenset("camilla elise charlotte effie peri beruka selena nyx".split())
COMMON_MOTHERS = frozenset("felicia azura mozu".split())
HOSHIDAN_CHILDREN = frozenset("shiro kiragi asugi selkie hisame mitama caeldori rhajat".split())
NOHRIAN_CHILDREN = frozenset("siegbert forrest ignatius velouria percy ophelia soleil nina".split())
COMMON_CHILDREN = CHILDREN - HOSHIDAN_CHILDREN - NOHRIAN_CHILDREN
ROYAL_SIBLINGS = (frozenset("ryoma hinoka takumi sakura".split()),
                  frozenset("xander camilla leo elise".split()))


def pair(first, second):
    return tuple(sorted((first, second)))


def female(unit, gender):
    return (gender == "female" if unit == "corrin" else
            gender == "male" if unit == "kana" else unit in FEMALE)


def support_id(unit, gender):
    return ("kana-f" if female(unit, gender) else "kana-m") if unit == "kana" else unit


def support_enabled(campaign, unit):
    return not (campaign == "revelation" and unit == "gunter")


def ordinary_support(campaign, gender, first, second):
    if first == second or not all(support_enabled(campaign, unit) for unit in (first, second)):
        return False
    if "corrin" in (first, second):
        return True
    a, b = support_id(first, gender), support_id(second, gender)
    extras = EXTRA_SUPPORTS[campaign]
    if b in extras.get(a, ()) or a in extras.get(b, ()):
        return True
    if female(first, gender) == female(second, gender):
        return False
    father, mother = (second, first) if female(first, gender) else (first, second)
    if first in CHILDREN and second in CHILDREN:
        return (first in COMMON_CHILDREN or second in COMMON_CHILDREN
                or first in HOSHIDAN_CHILDREN and second in HOSHIDAN_CHILDREN
                or first in NOHRIAN_CHILDREN and second in NOHRIAN_CHILDREN)
    return (father in COMMON_FATHERS and mother in COMMON_MOTHERS | HOSHIDAN_MOTHERS | NOHRIAN_MOTHERS
            or father in HOSHIDAN_FATHERS and mother in COMMON_MOTHERS | HOSHIDAN_MOTHERS
            or father in NOHRIAN_FATHERS and mother in COMMON_MOTHERS | NOHRIAN_MOTHERS)


def marriage_allowed(campaign, gender, first, second):
    if not ordinary_support(campaign, gender, first, second):
        return False
    if pair(first, second) == ("corrin", "kana"):
        return False
    if female(first, gender) == female(second, gender):
        return (pair(first, second) == ("corrin", "niles") and gender == "male"
                or pair(first, second) == ("corrin", "rhajat") and gender == "female")
    return not any({first, second} <= siblings for siblings in ROYAL_SIBLINGS)


def friendship_allowed(campaign, gender, first, second):
    return (first != second and second != "corrin"
            and female(first, gender) == female(second, gender)
            and ordinary_support(campaign, gender, first, second))


def point_requirements(campaign, gender, first, second, marriage):
    a, b = support_id(first, gender), support_id(second, gender)
    fast = FAST_SUPPORTS[campaign]
    points = (2, 5, 9, 14) if b in fast.get(a, ()) or a in fast.get(b, ()) else (3, 7, 11, 16)
    return points if marriage else points[:3]


@dataclass(frozen=True)
class RelationshipChoice:
    marriages: tuple = ()
    friendships: tuple = ()


@dataclass(frozen=True)
class Solution:
    marriages: tuple
    friendships: tuple
    roster: frozenset

    def parents(self, child, gender):
        fixed = FIXED_PARENT[child]
        for marriage in self.marriages:
            if fixed in marriage and female(marriage[0], gender) != female(marriage[1], gender):
                return marriage
        return ()


class FamilySolver:
    def __init__(self, campaign, gender, available, selected, eligible, size, policy):
        self.campaign = campaign
        self.gender = gender
        self.available = frozenset(available)
        self.selected = frozenset(selected)
        self.eligible = frozenset(eligible)
        self.size = size
        self.policy = policy
        self.candidates = lru_cache(maxsize=None)(self.candidates)
        self._consistent = lru_cache(maxsize=16384)(self._consistent)

    def candidates(self, child):
        fixed = FIXED_PARENT[child]
        if child not in self.available or fixed not in self.available:
            return ()
        return tuple(pair(fixed, other) for other in sorted(self.available - {fixed})
                     if female(fixed, self.gender) != female(other, self.gender)
                     and marriage_allowed(self.campaign, self.gender, fixed, other)
                     and (child not in self.selected or self.policy != "both"
                          or {fixed, other} <= self.eligible)
                     and (child not in self.selected or self.policy == "any" or fixed in self.eligible))

    def _roster(self, children, marriages):
        roster = set(self.selected)
        for child in children & self.selected:
            fixed = FIXED_PARENT[child]
            if self.policy != "any":
                roster.add(fixed)
            if self.policy == "both":
                for marriage in marriages:
                    if fixed in marriage:
                        roster.update(marriage)
        return frozenset(roster)

    def _consistent(self, marriages, friendships):
        spouses = {}
        friends = {}
        for first, second in marriages:
            if not {first, second} <= self.available or not marriage_allowed(
                    self.campaign, self.gender, first, second):
                return False
            if spouses.get(first, second) != second or spouses.get(second, first) != first:
                return False
            spouses[first], spouses[second] = second, first
        parents = {child: {fixed, spouses[fixed]} for child, fixed in FIXED_PARENT.items()
                   if fixed in spouses and female(fixed, self.gender) != female(spouses[fixed], self.gender)}
        # A child cannot marry their parent or sibling; Kana's parent may be a child.
        for first, second in marriages:
            if second in parents.get(first, ()) or first in parents.get(second, ()):
                return False
            if first in parents and second in parents and parents[first] == parents[second]:
                return False
        for first, second in friendships:
            if not {first, second} <= self.available or not friendship_allowed(
                    self.campaign, self.gender, first, second):
                return False
            if first != "corrin" and friends.get(first, second) != second:
                return False
            if first != "corrin" and (second in parents.get(first, ()) or first in parents.get(second, ())
                    or first in parents and second in parents and parents[first] == parents[second]):
                return False
            friends[first] = second
        # A child must be born before Corrin can marry them. This rules out circular Kana ancestry.
        if "kana" in parents and "corrin" in parents["kana"]:
            spouse = spouses["corrin"]
            if spouse in CHILDREN and "corrin" in parents.get(spouse, ()):
                return False
        return True

    def solve(self, marriages=(), friendships=(), requirements=(), recruit=(), complete=False,
              forbidden=()):
        """Search marriage/class alternatives and return one global witness."""
        marriages = tuple(sorted({pair(*members) for members in marriages}))
        friendships = tuple(sorted(set(friendships)))
        if any(marriage in forbidden for marriage in marriages):
            return None
        required_children = (self.selected & CHILDREN) | set(recruit)

        @lru_cache(maxsize=None)
        def search(pairs, friends, remaining):
            if not self._consistent(pairs, friends):
                return None
            children = required_children | {unit for relation in pairs + friends
                                           for unit in relation if unit in CHILDREN}
            roster = self._roster(children, pairs)
            if len(roster) > self.size or not roster <= self.eligible:
                return None
            unresolved = [child for child in sorted(children)
                          if not any(marriage in self.candidates(child) for marriage in pairs)]
            if unresolved and complete:
                return None
            constraints = []
            for index, alternatives in enumerate(remaining):
                if any(set(choice.marriages) <= set(pairs) and set(choice.friendships) <= set(friends)
                       for choice in alternatives):
                    continue
                constraints.append((index, alternatives))
            constraints.extend((-index - 1, tuple(RelationshipChoice((marriage,)) for marriage in self.candidates(child)))
                               for index, child in enumerate(unresolved))
            if constraints:
                def viable(alternatives):
                    candidates = []
                    if complete:
                        return candidates
                    for choice in alternatives:
                        new_pairs = tuple(sorted(set(pairs + choice.marriages)))
                        new_friends = tuple(sorted(set(friends + choice.friendships)))
                        if any(marriage in forbidden for marriage in new_pairs):
                            continue
                        if not self._consistent(new_pairs, new_friends):
                            continue
                        new_roster = self._roster(children, new_pairs)
                        if len(new_roster) <= self.size and new_roster <= self.eligible:
                            candidates.append((new_pairs, new_friends))
                    return candidates
                evaluated = [(index, viable(alternatives)) for index, alternatives in constraints]
                for group_female in (False, True):
                    matching = {}
                    for index, alternatives in evaluated:
                        if index >= 0:
                            continue
                        fixed = FIXED_PARENT[unresolved[-index - 1]]
                        if female(fixed, self.gender) != group_female:
                            continue
                        matching[fixed] = tuple(other for new_pairs, _ in alternatives
                                                for marriage in new_pairs if fixed in marriage
                                                for other in marriage if other != fixed)
                    if not distinct_partners_possible(matching):
                        return None
                index, alternatives = min(evaluated, key=lambda item: len(item[1]))
                next_remaining = remaining if index < 0 else remaining[:index] + remaining[index + 1:]
                for new_pairs, new_friends in alternatives:
                    witness = search(new_pairs, new_friends, next_remaining)
                    if witness:
                        return witness
                return None
            return Solution(pairs, friends, roster)

        # Handle restrictive class requirements first to avoid traversing unconstrained families.
        return search(marriages, friendships, tuple(sorted(requirements, key=len)))
