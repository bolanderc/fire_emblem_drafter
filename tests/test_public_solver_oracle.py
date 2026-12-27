"""Independent, exhaustive public API oracle over deliberately tiny games."""

import itertools
import random
import unittest
from unittest.mock import patch

from fire_emblem_drafter import BaseDraftOptions, DraftSearchExhausted, draft
from fire_emblem_drafter.models import Chapter, Character, Game, RouteChoice, RouteRestriction, Support, SupportBonus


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
