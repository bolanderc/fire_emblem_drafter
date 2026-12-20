"""Cross-check the bounded search and army matching against brute-force oracles."""

import itertools
import random
import unittest

from fire_emblem_drafter import FE10
from fire_emblem_drafter.drafting.coverage import covering_quota_slots
from fire_emblem_drafter.games.fe10.data import ARMIES, FLEXIBLE_UNITS
from fire_emblem_drafter.games.fe10.drafting import _army_requirements, _can_assign, _satisfies


def subsets(units, maximum=None):
    ordered = sorted(units)
    limit = len(ordered) if maximum is None else min(maximum, len(ordered))
    for count in range(limit + 1):
        for group in itertools.combinations(ordered, count):
            yield set(group)


def meets_quotas(requirements, selected):
    return all(len(candidates & selected) >= required for candidates, required in requirements)


class CoverageOracleTests(unittest.TestCase):
    def test_bounded_search_matches_exhaustive_search(self):
        rng = random.Random(732)
        universe = set("abcdef")
        # Include empty maps, overlapping requirements, repeated constraints,
        # impossible minima, pre-selected slots and multiple-slot quotas.
        for case in range(300):
            requirements = []
            for _ in range(rng.randrange(1, 8)):
                candidates = set(rng.sample(sorted(universe), rng.randrange(len(universe) + 1)))
                minimum = rng.randrange(len(candidates) + 2)
                requirements.append((candidates, minimum))
            already_selected = set(rng.sample(sorted(universe), rng.randrange(4)))
            budget = rng.randrange(len(universe) + 1)
            remaining = universe - already_selected
            feasible = any(meets_quotas(requirements, already_selected | selection)
                           for selection in subsets(remaining, budget))
            with self.subTest(case=case, requirements=requirements,
                              already_selected=already_selected, budget=budget):
                result = covering_quota_slots(requirements, already_selected, budget, random.Random(case))
                self.assertEqual(result is not None, feasible)
                if result is not None:
                    self.assertTrue(result <= remaining)
                    self.assertLessEqual(len(result), budget)
                    self.assertTrue(meets_quotas(requirements, already_selected | result))

    def test_memoized_impossible_overlapping_quotas(self):
        # All candidate combinations must fail. Multiple branches arrive
        # at the same reduced requirements with the same remaining budget.
        requirements = [
            ({"a", "b", "c"}, 2),
            ({"a", "b", "d"}, 2),
            ({"c", "d", "e"}, 2),
            ({"f", "g"}, 1),
        ]
        expected = any(meets_quotas(requirements, selected)
                       for selected in subsets(set("abcdefg"), 3))
        self.assertFalse(expected)
        self.assertIsNone(covering_quota_slots(requirements, set(), 3, random.Random(0)))


class ArmyMatchingOracleTests(unittest.TestCase):
    def test_matching_and_pinned_assignments_against_exhaustive_allocations(self):
        # These units include one forced member per army, three flexible
        # recruits, and Geoffrey, who arrives too late to cover the first map.
        universe = {"micaiah", "ike", "tibarn", "haar", "nephenee", "jill", "geoffrey"}
        chapters = {chapter.number: chapter for chapter in FE10.chapters}
        first_maps = {
            name: set(chapters[first].available_character_ids)
            for name, first, *_ in ARMIES
        }
        capacities = {name: capacity for name, _, _, capacity, *_ in ARMIES}
        requirements = _army_requirements(FE10.chapters)

        for selected in subsets(universe):
            flexible = sorted(selected & FLEXIBLE_UNITS)
            fixed = selected - FLEXIBLE_UNITS
            legal_assignments = []
            for values in itertools.product(first_maps, repeat=len(flexible)):
                assignment = dict(zip(flexible, values))
                if all(values.count(army) <= capacity for army, capacity in capacities.items()) and all(
                    fixed.intersection(candidates) or any(
                        assigned == army and unit in candidates for unit, assigned in assignment.items()
                    ) for army, candidates in first_maps.items()
                ):
                    legal_assignments.append(assignment)

            with self.subTest(selected=selected):
                self.assertEqual(bool(legal_assignments), _satisfies(requirements, selected))
                for pinned in subsets(flexible, maximum=2):
                    for army in first_maps:
                        expected = any(all(assignment[unit] == army for unit in pinned)
                                       for assignment in legal_assignments)
                        self.assertEqual(
                            _can_assign(FE10.chapters, selected, army, pinned, require_coverage=True),
                            expected,
                            msg=f"Pin {pinned} to {army}",
                        )

    def test_initial_army_capacity_includes_forced_units(self):
        # Greil has 14 flexible places. Pinning 15 flexible units would
        # exceed its capacity even when chapter coverage is disabled.
        pinned = set(sorted(FLEXIBLE_UNITS)[:15])
        self.assertFalse(_can_assign(FE10.chapters, pinned, "greil", pinned, require_coverage=False))
        self.assertTrue(_can_assign(FE10.chapters, pinned, "silver", pinned, require_coverage=False))
