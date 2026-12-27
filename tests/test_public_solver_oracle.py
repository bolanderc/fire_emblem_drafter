"""Independent, exhaustive public API oracle over deliberately tiny games."""

import itertools
import random
import unittest
from unittest.mock import patch
from dataclasses import replace

from fire_emblem_drafter import BaseDraftOptions, DraftSearchExhausted, draft
from fire_emblem_drafter.models import Chapter, Character, Game, RouteChoice, RouteRestriction, Support, SupportBonus
from fire_emblem_drafter.models.support import AwakeningSupport
from fire_emblem_drafter.drafting.contract import family_supports_feasible
from fire_emblem_drafter.drafting.result import DraftResult


def small_game(units, maps, pairs, choices=()):
    characters = tuple(Character(unit, unit.upper(), "", (("extra",) if unit == "f" else ("start",)),
                                 tuple(other for other in units if tuple(sorted((unit, other))) in pairs),
                                 is_lord=unit == "a") for unit in sorted(units))
    chapters = tuple(Chapter(cid, cid, cid, "story", route_choice_id=route, optional=optional,
                             available_character_ids=tuple(sorted(present)))
                     for cid, route, optional, present in maps)
    support_rows = tuple(Support(members, ("", ""), (SupportBonus(),) * 3) for members in sorted(pairs))
    routes = (RouteRestriction("fork", "Fork", ("story",),
                              tuple(RouteChoice(name, name, "", tuple(sorted(excluded))) for name, excluded in choices)),) if choices else ()
    return Game("oracle", "Oracle", ("story",), characters, chapters, support_rows,
                route_restrictions=routes, support_campaigns=("story",))


def legal_rosters(units, maps, pairs, choices, options):
    """Enumerate all rosters and route witnesses independently of the engine."""
    required = set(options.required_characters)
    if options.require_lords:
        required.add("a")
    free = {"a"} & required if not options.lords_count_toward_size else set()
    for group in itertools.combinations(sorted(units - free), options.team_size):
        team = set(group) | free
        if not required <= team or team & set(options.excluded_characters):
            continue
        for route, excluded in choices:
            if options.route_choices and route != options.route_choices["fork"]:
                continue
            if team & excluded:
                continue
            active = [row for row in maps if row[1] is None or row[1] == route]
            if options.require_chapter_coverage:
                cover = [row for row in active if not row[2] or options.coverage_scope == "reachable"
                         or options.coverage_scope == "required" and row[0] == "extra" and "f" in team]
                if any(not team & row[3] for row in cover):
                    continue
            if options.require_recruit_supports:
                partners = {unit for pair in pairs if set(pair) <= team
                            and any(set(pair) <= row[3] for row in active) for unit in pair}
                if not team - {"a"} <= partners:
                    continue
            yield frozenset(team), route


class PublicSolverOracleTests(unittest.TestCase):
    def test_mutually_exclusive_support_witnesses(self):
        units = set("abcd")
        maps = (("start", None, False, {"a"}), ("left", "left", False, {"a", "b"}),
                ("right", "right", False, {"c", "d"}))
        pairs = {("a", "b"), ("c", "d")}
        choices = (("left", set()), ("right", set()))
        game = small_game(units, maps, pairs, choices)
        options = BaseDraftOptions("story", 4, require_recruit_supports=True, seed=7)
        with self.assertRaises(ValueError):
            draft(game, options)
        result = draft(game, BaseDraftOptions("story", 2, require_recruit_supports=True,
                                               required_characters=("a", "b"), seed=7))
        self.assertEqual([choice.id for choice in result.routes[0].compatible_choices], ["left"])

    def test_public_solver_matches_small_exhaustive_oracle(self):
        rng = random.Random(2048)
        units = set("abcdef")
        for case in range(160):
            maps = (("start", None, False, set(rng.sample(list("abcde"), rng.randint(1, 5)))),
                    ("extra", None, True, set(rng.sample(list("abcde"), rng.randint(1, 5)))),
                    ("left", "left", False, set(rng.sample(sorted(units), rng.randint(1, 6)))),
                    ("right", "right", False, set(rng.sample(sorted(units), rng.randint(1, 6)))))
            pairs = {members for members in itertools.combinations(sorted(units), 2) if rng.random() < .35}
            choices = (("left", set(rng.sample(list("bcde"), rng.randrange(2)))),
                       ("right", set(rng.sample(list("bcde"), rng.randrange(2)))))
            game = small_game(units, maps, pairs, choices)
            required = tuple(rng.sample(sorted(units), rng.randrange(2)))
            excluded = tuple(rng.sample(sorted(units - set(required)), rng.randrange(2)))
            options = BaseDraftOptions("story", rng.randint(1, 5), require_lords=case % 3 == 0,
                                       lords_count_toward_size=case % 4 != 0,
                                       required_characters=required, excluded_characters=excluded,
                                       require_recruit_supports=case % 2 == 0,
                                       coverage_scope=("required", "story", "reachable")[case % 3],
                                       require_chapter_coverage=case % 5 != 0, seed=case)
            expected = set(legal_rosters(units, maps, pairs, choices, options))
            with self.subTest(case=case):
                if not expected:
                    with self.assertRaises(ValueError):
                        draft(game, options)
                    continue
                result = draft(game, options)
                actual = frozenset(character.id for character in result.characters)
                reported = {choice.id for choice in result.routes[0].compatible_choices}
                self.assertTrue(reported)
                self.assertTrue(all((actual, route) in expected for route in reported))

    def test_proven_infeasibility_and_search_exhaustion_are_distinct(self):
        game = small_game(set("ab"), (("start", None, False, {"a", "b"}),), set())
        with self.assertRaises(ValueError) as impossible:
            draft(game, BaseDraftOptions("story", 3))
        self.assertNotIsInstance(impossible.exception, DraftSearchExhausted)
        with patch("fire_emblem_drafter.drafting.engine._draft_native", side_effect=DraftSearchExhausted("bounded")):
            with self.assertRaises(DraftSearchExhausted):
                draft(game, BaseDraftOptions("story", 1))
        with self.assertRaisesRegex(ValueError, "Retainer requirements are unavailable"):
            draft(game, BaseDraftOptions("story", 1, require_retainers=True))


class FamilySupportOracleTests(unittest.TestCase):
    def test_relationship_witnesses_against_exhaustive_matchings(self):
        rng = random.Random(118)
        possible = tuple(itertools.product(("m1", "m2", "m3"), ("f1", "f2", "f3")))
        children = ("child1", "child2", "child3", "child4")

        def distinct(pairs):
            people = [unit for pair in pairs for unit in pair]
            return len(set(people)) == len(people)

        matchings = [frozenset(tuple(sorted(p)) for p in pairs)
                     for count in range(4) for pairs in itertools.combinations(possible, count) if distinct(pairs)]
        for case in range(100):
            requirements = {unit: [frozenset(tuple(sorted(p)) for p in rng.sample(possible, rng.randint(1, 2)))
                                   for _ in range(rng.randrange(4))] for unit in children}
            rows = tuple(AwakeningSupport((unit, "partner"), ("", ""), (), ordinary_support=False,
                                          family_conditions=tuple(tuple(sorted(group)) for group in requirements[unit]))
                         for unit in children)
            result = DraftResult("fe13", "story", False, (), (), rows, (),
                                 eligible_support_partners=tuple((unit, ("partner",)) for unit in children),
                                 required_support_character_ids=children)
            fixed = rng.choice(matchings)
            expected = any(fixed <= matching and all(any(group <= matching for group in requirements[unit])
                                                      for unit in children) for matching in matchings)
            with self.subTest(case=case):
                self.assertEqual(family_supports_feasible(result, fixed, False, distinct), expected)
                self.assertEqual(family_supports_feasible(result, fixed, True, distinct),
                                 all(any(group <= fixed for group in requirements[unit]) for unit in children))
        self.assertTrue(family_supports_feasible(replace(result, required_support_character_ids=()), (), False, distinct))
