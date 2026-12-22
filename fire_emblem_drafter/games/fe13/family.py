"""Bounded marriage matching with dependent recruitment and class eligibility."""

from dataclasses import dataclass
from functools import lru_cache

from .classes import base_classes
from .data import CHILDREN, FIXED_PARENT, MAIDEN, gender_of
from .supports import marriage_candidates, ordinary_points, pair


@dataclass(frozen=True)
class FamilySolution:
    marriages: tuple
    required_roster: frozenset
    recruited_children: frozenset

    def parents(self, child):
        fixed = FIXED_PARENT[child]
        return next((members for members in self.marriages if fixed in members), ())


def _valid_pair(members, gender, available):
    first, second = members
    if MAIDEN in members:
        return set(members) == {"chrom", MAIDEN}
    return set(members) <= available and len(ordinary_points(first, second, gender)) == 4


def _bindings(marriages, gender, available):
    partners = {}
    for members in marriages:
        if not isinstance(members, (tuple, list)) or len(members) != 2:
            return None
        first, second = members
        if not _valid_pair(members, gender, available):
            return None
        if partners.get(first, second) != second or partners.get(second, first) != first:
            return None
        partners[first], partners[second] = second, first
    return partners


def _parent_pair(child, partners):
    fixed = FIXED_PARENT[child]
    return pair(fixed, partners[fixed]) if fixed in partners else ()


def _class_compatible(child, parents, partners, gender, rules, dlc):
    if child not in rules:
        return True
    grandparents = ()
    if child == "morgan":
        spouse = next(parent for parent in parents if parent != "robin")
        if spouse in CHILDREN:
            grandparents = _parent_pair(spouse, partners)
            if not grandparents:
                # The spouse's own inherited class access is unresolved.
                return True
    return rules[child] in base_classes(child, gender, parents, dlc, grandparents)


def _family_compatible(partners, children):
    parent_sets = {child: set(_parent_pair(child, partners)) for child in children}
    for first, second in partners.items():
        if (first in parent_sets.get(second, ()) or second in parent_sets.get(first, ())
                or parent_sets.get(first, set()) & parent_sets.get(second, set())):
            return False
    return True


def _can_match(unresolved, gender):
    """Every set of same-gender fixed parents needs distinct spouses."""
    for group_gender in ("male", "female"):
        owners = {}

        def augment(unit, visited):
            for other in unresolved[unit]:
                if other in visited:
                    continue
                visited.add(other)
                if other not in owners or augment(owners[other], visited):
                    owners[other] = unit
                    return True
            return False

        for unit in unresolved:
            if gender_of(unit, gender) == group_gender and not augment(unit, set()):
                return False
    return True


@lru_cache(maxsize=16)
def _candidate_domains(gender, available):
    domains = {unit: marriage_candidates(unit, gender, available)
               for unit in set(FIXED_PARENT.values())}
    domains["chrom"] += (MAIDEN,)
    return domains


def solve_family(gender, available, drafted_children, required_roster, roster_pool, budget,
                 policy, marriages=(), class_rules=None, dlc=False, complete=False, recruit_children=(),
                 forbidden_marriages=()):
    """Find one witness; callers never commit it as the player's marriage plan.

    Search only unresolved fixed parents. Adding a spouse reserves both ends
    of a marriage; a child spouse recursively introduces its own recruitment.
    Required roster membership and class constraints prune the matching.
    """
    available = set(available)
    initial = _bindings(marriages, gender, available)
    forbidden = set(forbidden_marriages)
    if initial is None or any(pair(unit, other) in forbidden for unit, other in initial.items()):
        return None
    class_rules = class_rules or {}
    drafted_children = set(drafted_children)
    must_recruit = drafted_children | {"lucina"} | (set(initial) & CHILDREN) | set(recruit_children)
    required_roster = set(required_roster)
    if policy != "any":
        required_roster.update(FIXED_PARENT[child] for child in drafted_children)
    if not required_roster <= roster_pool or len(required_roster) > budget:
        return None

    candidate_cache = _candidate_domains(gender, frozenset(available))
    failed = set()

    def search(partners, children):
        # A matching may introduce recruitment of an otherwise undrafted spouse.
        children = children | (set(partners) & CHILDREN)
        forced = required_roster.copy()
        unresolved = {}
        for child in sorted(children):
            fixed = FIXED_PARENT[child]
            if fixed in partners:
                parents = _parent_pair(child, partners)
                if not _class_compatible(child, parents, partners, gender, class_rules, dlc):
                    return None
                if policy == "both" and child in drafted_children:
                    forced.update(parents)
            else:
                if complete:
                    return None
                candidates = []
                for other in candidate_cache[fixed]:
                    if other in partners or pair(fixed, other) in forbidden:
                        continue
                    parents = pair(fixed, other)
                    if policy == "both" and child in drafted_children and not set(parents) <= roster_pool:
                        continue
                    if not _class_compatible(child, parents, partners, gender, class_rules, dlc):
                        continue
                    candidates.append(other)
                unresolved[fixed] = candidates
        if not forced <= roster_pool or len(forced) > budget or not _family_compatible(partners, children):
            return None
        if not unresolved:
            return FamilySolution(tuple(sorted({pair(unit, other) for unit, other in partners.items()})),
                                  frozenset(forced), frozenset(children))
        if not _can_match(unresolved, gender):
            return None

        # A strict policy cannot fit more distinct, as-yet-unmatched parents
        # than the remaining roster capacity. Fixed parents are already forced.
        if policy == "both":
            strict = {FIXED_PARENT[child] for child in drafted_children if FIXED_PARENT[child] in unresolved}
            if strict and all(gender_of(unit, gender) == gender_of(next(iter(strict)), gender) for unit in strict):
                additional = [unit for unit in strict if not set(unresolved[unit]) & forced]
                if len(forced) + len(additional) > budget:
                    return None

        state = (tuple(sorted(partners.items())), frozenset(children))
        if state in failed:
            return None
        fixed = min(unresolved, key=lambda unit: (len(unresolved[unit]), unit))
        for other in unresolved[fixed]:
            if other == fixed or other in partners:
                continue
            updated = dict(partners)
            updated[fixed], updated[other] = other, fixed
            result = search(updated, children)
            if result is not None:
                return result
        failed.add(state)
        return None

    return search(initial, must_recruit)
