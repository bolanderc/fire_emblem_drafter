import random
import unittest

from fire_emblem_drafter import DraftOptions, FE7, draft
from fire_emblem_drafter.drafting.coverage import covering_slots
from fire_emblem_drafter.models import Chapter, Character, Game, RouteChoice, RouteRestriction


class CoverageTests(unittest.TestCase):
    def test_fe7_every_campaign_and_optional_prelude(self):
        for campaign, prelude in (("lyn", False), ("eliwood", False), ("eliwood", True),
                                  ("hector", False), ("hector", True)):
            for seed in range(10):
                with self.subTest(campaign=campaign, prelude=prelude, seed=seed):
                    result = draft(FE7, DraftOptions(campaign, 10, include_lyn=prelude, seed=seed))
                    self.assertTrue(all(coverage.covered for coverage in result.chapter_coverage if coverage.coverage_required))
                    self.assertGreater(len(result.chapter_coverage), 0)
                    map_ids = {coverage.chapter.id for coverage in result.chapter_coverage}
                    self.assertEqual("lyn:7x" in map_ids, campaign == "lyn" or prelude)
                    self.assertEqual("hector:19xx" in map_ids, campaign == "hector" and prelude)
                    if campaign != "lyn":
                        self.assertIn(f"{campaign}:13x", map_ids)

    def test_fe7_prelude_requires_its_own_starter(self):
        with self.assertRaisesRegex(ValueError, "covers"):
            draft(FE7, DraftOptions("hector", 1, include_lyn=True))
        result = draft(FE7, DraftOptions("hector", 2, include_lyn=True, required_characters=("lyn", "matthew")))
        self.assertTrue(all(coverage.covered for coverage in result.chapter_coverage if coverage.coverage_required))
        self.assertFalse(any("merlinus" in coverage.usable_character_ids for coverage in result.chapter_coverage))

    def test_fe7_draft_without_main_lord(self):
        result = draft(FE7, DraftOptions("hector", 1, excluded_characters=("hector",), seed=7))
        self.assertEqual([entry.id for entry in result.drafted], ["matthew"])
        self.assertTrue(all(coverage.covered for coverage in result.chapter_coverage if coverage.coverage_required))
        with self.assertRaisesRegex(ValueError, "covers"):
            draft(FE7, DraftOptions("hector", 10, excluded_characters=("hector", "matthew")))

    def test_fe7_availability_tracks_ninian_and_nils_separately(self):
        chapters = {chapter.id: chapter for chapter in FE7.chapters}
        for first, replacement, unavailable, final in (
            ("eliwood:20", "eliwood:28", "eliwood:29x", "eliwood:f1"),
            ("hector:21", "hector:30", "hector:31x", "hector:f1"),
        ):
            self.assertIn("ninian", chapters[first].available_character_ids)
            self.assertNotIn("nils", chapters[first].available_character_ids)
            self.assertIn("nils", chapters[replacement].available_character_ids)
            self.assertNotIn("ninian", chapters[replacement].available_character_ids)
            self.assertNotIn("nils", chapters[unavailable].available_character_ids)
            self.assertIn("nils", chapters[final].available_character_ids)

    def test_coverage_constrains_reported_routes(self):
        characters = (Character("a", "A", "light", ("story:1",)), Character("b", "B", "fire", ("story:1",)))
        chapters = (
            Chapter("story:1", "1", "Start", "story", available_character_ids=("a", "b")),
            Chapter("story:2:left", "2", "Left", "story", "left", available_character_ids=("a",)),
            Chapter("story:2:right", "2", "Right", "story", "right", available_character_ids=("b",)),
        )
        game = Game("sample", "Sample", ("story",), characters, chapters, (), route_restrictions=(
            RouteRestriction("path", "Path", ("story",), (RouteChoice("left", "Left", ""), RouteChoice("right", "Right", ""))),
        ))
        result = draft(game, DraftOptions("story", 1, required_characters=("a",), seed=7))
        self.assertEqual([choice.id for choice in result.routes[0].compatible_choices], ["left"])
        self.assertEqual({coverage.chapter.id for coverage in result.chapter_coverage}, {"story:1", "story:2:left"})
        result = draft(game, DraftOptions("story", 1, required_characters=("a",), require_chapter_coverage=False, seed=7))
        self.assertEqual([choice.id for choice in result.routes[0].compatible_choices], ["left", "right"])
        right = next(coverage for coverage in result.chapter_coverage if coverage.chapter.id == "story:2:right")
        self.assertFalse(right.covered)

    def test_bounded_search_can_backtrack(self):
        requirements = [{"a", "b"}, {"a", "c"}, {"b", "d"}, {"b", "c"}]
        for seed in range(10):
            selected = covering_slots(requirements, set(), 2, random.Random(seed))
            self.assertIsNotNone(selected)
            self.assertTrue(all(selected & options for options in requirements))
        self.assertIsNone(covering_slots(requirements, set(), 1, random.Random(0)))
        self.assertIsNone(covering_slots([set()], set(), 4, random.Random(0)))
