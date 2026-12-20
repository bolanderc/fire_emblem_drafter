import unittest
from dataclasses import replace

from fire_emblem_drafter import FE7, FE8, FE9, FE10, DraftOptions, draft
from fire_emblem_drafter.games import gba_supports
from fire_emblem_drafter.games.fe9 import supports as fe9_supports
from fire_emblem_drafter.games.fe10 import supports as fe10_supports
from fire_emblem_drafter.models import (
    Chapter, Character, Game, InnateSupport, RouteChoice, RouteRestriction,
    Support, SupportBonus,
)


class GameValidationTests(unittest.TestCase):
    def setUp(self):
        self.characters = (
            Character("a", "A", "light", ("story:1",), ("b",)),
            Character("b", "B", "fire", ("story:1",), ("a",)),
        )
        self.chapter = Chapter(
            "story:1", "1", "Start", "story", available_character_ids=("a", "b"),
        )
        self.support = Support(
            ("a", "b"), ("light", "fire"), (SupportBonus(),) * 3,
        )
        self.route = RouteRestriction(
            "path", "Path", ("story",),
            (RouteChoice("left", "Left", ""), RouteChoice("right", "Right", "")),
        )
        self.game = Game(
            "example", "Example", ("story",), self.characters, (self.chapter,),
            (self.support,), route_restrictions=(self.route,),
        )

    def assert_invalid(self, message, **changes):
        with self.assertRaisesRegex(ValueError, message):
            replace(self.game, **changes)

    def test_duplicate_ids(self):
        for changes in (
            {"characters": self.characters + (self.characters[0],)},
            {"chapters": (self.chapter, self.chapter)},
        ):
            with self.subTest(changes=changes):
                self.assert_invalid("Character and chapter IDs must be unique", **changes)
        for routes in (
            (self.route, self.route),
            (self.route, replace(self.route, id="another")),
            (replace(self.route, choices=(self.route.choices[0],) * 2),),
        ):
            with self.subTest(routes=routes):
                self.assert_invalid("Route restriction and choice IDs must be unique",
                                    route_restrictions=routes)

    def test_route_and_campaign_validation(self):
        self.assert_invalid("Unknown postlude campaign", postlude_campaign="missing")
        for route in (
            replace(self.route, choices=()),
            replace(self.route, campaigns=("missing",)),
        ):
            with self.subTest(route=route):
                self.assert_invalid("Invalid route restriction", route_restrictions=(route,))
        invalid_choice = replace(self.route.choices[0], excluded_character_ids=("missing",))
        self.assert_invalid("Unknown character in route choice", route_restrictions=(
            replace(self.route, choices=(invalid_choice, self.route.choices[1])),
        ))
        self.assert_invalid("Unknown chapter campaign",
                            chapters=(replace(self.chapter, campaign="missing"),))
        self.assert_invalid("Unknown or inapplicable chapter route",
                            chapters=(replace(self.chapter, route_choice_id="missing"),))
        self.assert_invalid("Unknown or inapplicable chapter route", campaigns=("story", "other"),
                            chapters=(replace(self.chapter, campaign="other", route_choice_id="left"),))

    def test_chapter_availability_and_prelude_validation(self):
        for chapter in (
            replace(self.chapter, available_character_ids=("missing",)),
            replace(self.chapter, free_guest_character_ids=("missing",)),
            replace(self.chapter, free_guest_character_ids=("a",)),
        ):
            with self.subTest(chapter=chapter):
                self.assert_invalid("Invalid available characters or guests", chapters=(chapter,))
        self.assert_invalid("Chapter requires an undefined prelude",
                            chapters=(replace(self.chapter, requires_prelude=True),))

    def test_ranked_support_validation(self):
        for supports in (
            (replace(self.support, character_ids=("a", "a")),),
            (replace(self.support, character_ids=("a", "missing")),),
            (self.support, replace(self.support, character_ids=("b", "a"))),
        ):
            with self.subTest(supports=supports):
                self.assert_invalid("Invalid support pair", supports=supports)
        self.assert_invalid("Support affinity mismatch",
                            supports=(replace(self.support, affinities=("fire", "light")),))
        for requirements in ((1, 2), (4, 2, 3), (-1, 2, 3)):
            with self.subTest(requirements=requirements):
                self.assert_invalid("Invalid support chapter requirements",
                                    supports=(replace(self.support, chapter_requirements=requirements),))

    def test_innate_support_validation(self):
        for bond in (
            InnateSupport(("a", "a"), critical_bonus=5),
            InnateSupport(("a", "missing"), critical_bonus=5),
            InnateSupport(("a", "b"), critical_bonus=5, campaigns=("missing",)),
            InnateSupport(("a", "b"), critical_bonus=5, critical_avoid_bonus=-1),
            InnateSupport(("a", "b"), critical_immunity=True, critical_avoid_bonus=5),
            InnateSupport(("a", "b"), critical_bonus=5, critical_immunity=True),
            InnateSupport(("a", "b")),
        ):
            with self.subTest(bond=bond):
                self.assert_invalid("Invalid innate support", innate_supports=(bond,))

    def test_character_validation(self):
        first, second = self.characters
        self.assert_invalid("Character requires an undefined postlude",
                            characters=(replace(first, postlude_unlock="Clear"), second))
        for uses_clears, unlock in ((False, "Clear"), (True, "")):
            with self.subTest(uses_clears=uses_clears, unlock=unlock):
                self.assert_invalid("Invalid postlude clear requirement",
                                    postlude_campaign="story", postlude_uses_clears=uses_clears,
                                    characters=(replace(first, postlude_unlock=unlock,
                                                        postlude_minimum_clears=3), second))
        for recruitment in ((), ("story:missing",)):
            with self.subTest(recruitment=recruitment):
                self.assert_invalid("Invalid recruitment chapters",
                                    characters=(replace(first, recruitment_chapter_ids=recruitment), second))
        self.assert_invalid("Support partners do not match game supports",
                            characters=(replace(first, support_partner_ids=()), second))


class PublicValidationTests(unittest.TestCase):
    def test_support_calculators_reject_invalid_inputs(self):
        for module in (gba_supports, fe9_supports, fe10_supports):
            with self.subTest(module=module.__name__):
                with self.assertRaisesRegex(ValueError, "Support rank must be"):
                    module.support_bonus("fire", "light", "S")
                for first, second in (("missing", "fire"), ("fire", "missing")):
                    with self.assertRaisesRegex(ValueError, "Unknown affinity: missing"):
                        module.support_bonus(first, second, "C")
                self.assertEqual(module.support_bonus("FIRE", "LIGHT", "c"),
                                 module.support_bonus("fire", "light", "C"))

        for game in (FE7, FE8, FE9, FE10):
            with self.subTest(game=game.id):
                pair = game.supports[0]
                self.assertEqual(pair.bonus("a"), pair.bonuses[2])
                with self.assertRaisesRegex(ValueError, "Support rank must be"):
                    pair.bonus("S")

    def test_draft_option_validation_and_linked_slot_id(self):
        result = draft(FE7, DraftOptions(
            "hector", 1, required_characters=("ninian-nils",), require_chapter_coverage=False,
            seed=42,
        ))
        self.assertEqual([entry.id for entry in result.drafted], ["ninian-nils"])
        self.assertEqual({member.id for member in result.drafted[0].characters}, {"ninian", "nils"})

        for game, options, message in (
            (FE7, DraftOptions("hector", 12, include_postlude=True), "no supported postlude"),
            (FE10, DraftOptions("story", 12, route_choices={"unknown": "a"}), "Unknown Radiant Dawn route"),
            (FE10, DraftOptions("story", 12, route_choices={"jill-defection": "wrong"}), "Unknown route choice"),
        ):
            with self.subTest(game=game.id, options=options), self.assertRaisesRegex(ValueError, message):
                draft(game, options)
