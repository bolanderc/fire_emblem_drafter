import unittest

from fire_emblem_drafter import FE7, FE8, FE9, DraftOptions, draft
from fire_emblem_drafter.games.fe9.supports import support_bonus
from fire_emblem_drafter.models import SupportBonus


class FE9DataTests(unittest.TestCase):
    def test_complete_data(self):
        self.assertEqual(len(FE9.characters), 51)
        self.assertEqual(sum(not c.postlude_unlock for c in FE9.characters), 46)
        self.assertEqual(len(FE9.supports), 68)
        self.assertEqual(len(FE9.innate_supports), 30)
        self.assertEqual(sum(c.campaign == "story" for c in FE9.chapters), 34)
        self.assertEqual(sum(c.campaign == "trial-maps" for c in FE9.chapters), 6)

    def test_availability_and_temporary_departures(self):
        maps = {chapter.number: set(chapter.available_character_ids)
                for chapter in FE9.chapters if chapter.campaign == "story"}
        self.assertEqual(maps["p"], {"ike"})
        self.assertIn("titania", maps["2"])
        self.assertFalse({"oscar", "boyd", "rhys"} & maps["3"])
        self.assertNotIn("shinon", maps["6"])
        self.assertTrue({"shinon", "gatrie"} <= maps["7"])
        self.assertNotIn("gatrie", maps["8"])
        self.assertIn("gatrie", maps["13"])
        self.assertNotIn("shinon", maps["18"])
        self.assertIn("shinon", maps["19"])
        self.assertFalse({"lethe", "mordecai"} & maps["9"])
        self.assertTrue({"lethe", "mordecai"} <= maps["10"])
        self.assertFalse({"muarim", "tormod"} & maps["15"])
        self.assertTrue({"muarim", "tormod"} <= maps["16"])
        self.assertEqual(maps["17-1"], maps["17-4"])
        self.assertFalse({"reyson", "janaff", "ulki"} & maps["17-4"])
        self.assertTrue({"reyson", "janaff", "ulki"} <= maps["18"])
        self.assertEqual(maps["27-2"], {"ike", "mist"})
        self.assertNotIn("elincia", maps["28"])
        self.assertIn("elincia", maps["endgame"])

    def test_affinity_bonus_and_chapter_thresholds(self):
        self.assertEqual(support_bonus("earth", "earth", "A"), SupportBonus(avoid=30))
        self.assertEqual(support_bonus("fire", "dark", "A"),
                         SupportBonus(attack=3, hit=7, avoid=7))
        self.assertEqual(support_bonus("water", "light", "C"),
                         SupportBonus(defense=1, hit=2))
        self.assertEqual(support_bonus("heaven", "thunder", "B"),
                         SupportBonus(defense=1, hit=10, avoid=5))
        pairs = {frozenset(s.character_ids): s for s in FE9.supports}
        self.assertEqual(pairs[frozenset(("ike", "titania"))].chapter_requirements, (8, 11, 26))
        self.assertEqual(pairs[frozenset(("rolf", "shinon"))].chapter_requirements, (0, 2, 4))
        self.assertEqual(pairs[frozenset(("ike", "elincia"))].chapter_requirements, (1, 1, 2))
        for game in (FE7, FE8):
            self.assertTrue(all(s.chapter_requirements is None for s in game.supports))
            self.assertEqual(game.innate_supports, ())


class FE9DraftTests(unittest.TestCase):
    def test_story_coverage_and_lord_policy(self):
        result = draft(FE9, DraftOptions("story", 1, seed=5))
        self.assertEqual([e.id for e in result.drafted], ["ike"])
        self.assertEqual(len(result.chapter_coverage), 34)
        self.assertTrue(all(c.covered for c in result.chapter_coverage if c.coverage_required))
        without_ike = draft(FE9, DraftOptions("story", 10, excluded_characters=("ike",), seed=42))
        self.assertTrue(without_ike.coverage_feasible)
        self.assertNotIn("ike", {c.id for c in without_ike.characters})
        self.assertEqual(without_ike.chapter_coverage[0].scripted_free_character_ids, ("ike",))
        result = draft(FE9, DraftOptions("story", 0, require_lords=True, lords_count_toward_size=False))
        self.assertEqual([e.id for e in result.free], ["ike"])
        self.assertTrue(all(c.covered for c in result.chapter_coverage if c.coverage_required))
        result = draft(FE9, DraftOptions("story", 1, required_characters=("mist",),
                                         require_chapter_coverage=False))
        self.assertTrue(result.chapter_coverage[0].covered)
        self.assertFalse(result.coverage_feasible)
        self.assertTrue(next(c for c in result.chapter_coverage if c.chapter.id == "story:27-2").covered)

    def test_routes_and_maximum_story_roster(self):
        for campaign in ("story", "trial-maps"):
            with self.subTest(campaign=campaign):
                for pair in (("ena", "nasir"), ("tibarn", "naesala"), ("naesala", "giffca")):
                    with self.assertRaises(ValueError):
                        draft(FE9, DraftOptions(campaign, 10, required_characters=pair))
        result = draft(FE9, DraftOptions("story", 43, route_choices={
            "black-knight": "nasir", "royal-laguz": "tibarn",
        }))
        self.assertEqual(result.team_size, 43)
        self.assertTrue(all(route.required for route in result.routes))
        ids = {c.id for c in result.characters}
        self.assertTrue({"tibarn", "nasir"} <= ids)
        self.assertFalse({"ena", "naesala", "giffca", "oliver"} & ids)
        with self.assertRaises(ValueError):
            draft(FE9, DraftOptions("story", 44))
        result = draft(FE9, DraftOptions("story", 1))
        self.assertEqual([len(route.compatible_choices) for route in result.routes], [2, 3])

    def test_support_pool_and_directional_innate_supports(self):
        result = draft(FE9, DraftOptions("story", 5,
            required_characters=("ike", "mist", "soren", "oscar", "boyd")))
        ids = {c.id for c in result.characters}
        self.assertEqual(result.supports, tuple(
            s for s in FE9.supports if set(s.character_ids) <= ids))
        self.assertEqual({s.character_ids for s in result.innate_supports},
                         {("ike", "mist"), ("ike", "soren"), ("oscar", "boyd")})
        protection = next(s for s in result.innate_supports if s.critical_immunity)
        self.assertEqual(protection.character_ids, ("ike", "soren"))

    def test_trial_map_unlock_conditions(self):
        for difficulty, links, expected in (
            ("easy", (), {"1"}),
            ("normal", (), {"1", "2"}),
            ("hard", (), {"1", "2", "3"}),
            ("easy", ("fe7",), {"1", "4", "5"}),
            ("normal", ("fe8",), {"1", "2", "4", "6"}),
            ("hard", ("fe7", "fe8"), {"1", "2", "3", "4", "5", "6"}),
        ):
            with self.subTest(difficulty=difficulty, links=links):
                result = draft(FE9, DraftOptions("trial-maps", 5, difficulty=difficulty,
                                                linked_gba_games=links, seed=1))
                self.assertEqual({c.chapter.number for c in result.chapter_coverage}, expected)
                self.assertTrue(all(c.covered for c in result.chapter_coverage if c.coverage_required))
                self.assertTrue(all(not c.postlude_unlock for c in result.characters))
                self.assertTrue(all("oliver" not in c.chapter.available_character_ids
                                    for c in result.chapter_coverage))

    def test_trial_character_unlock_thresholds_and_bonds(self):
        for character, clears in (("oliver", 3), ("shiharam", 5), ("petrine", 7),
                                  ("bryce", 10), ("ashnard", 15)):
            with self.subTest(character=character):
                with self.assertRaises(ValueError):
                    draft(FE9, DraftOptions("trial-maps", 1, required_characters=(character,),
                                            completed_story_clears=clears - 1))
                result = draft(FE9, DraftOptions("trial-maps", 1, required_characters=(character,),
                                                completed_story_clears=clears))
                self.assertEqual(result.drafted[0].id, character)
                self.assertTrue(all(c.covered for c in result.chapter_coverage if c.coverage_required))
                self.assertEqual(result.postlude_unlocks[0].character_id, character)
        result = draft(FE9, DraftOptions("trial-maps", 4, completed_story_clears=15,
            required_characters=("jill", "shiharam", "ashnard", "petrine")))
        self.assertEqual({s.character_ids for s in result.innate_supports},
                         {("jill", "shiharam"), ("ashnard", "petrine")})
        with self.assertRaises(ValueError):
            draft(FE9, DraftOptions("story", 2, required_characters=("oliver",),
                                    completed_story_clears=15))

    def test_combined_story_and_trial_maps(self):
        options = DraftOptions("story", 12, include_postlude=True, completed_story_clears=3,
                               required_characters=("oliver",), seed=42)
        result = draft(FE9, options)
        self.assertEqual(result, draft(FE9, options))
        self.assertTrue(result.include_postlude)
        self.assertEqual(len(result.chapter_coverage), 36)
        self.assertTrue(all(c.covered for c in result.chapter_coverage if c.coverage_required))
        self.assertTrue(all("oliver" not in c.usable_character_ids
                            for c in result.chapter_coverage if c.chapter.campaign == "story"))
        self.assertTrue(all("oliver" in c.usable_character_ids
                            for c in result.chapter_coverage if c.chapter.campaign == "trial-maps"))
        with self.assertRaises(ValueError):
            draft(FE9, DraftOptions("story", 1, include_postlude=True,
                                    required_characters=("oliver",), completed_story_clears=3))

    def test_invalid_trial_options(self):
        for options in (
            {"completed_story_clears": 0}, {"completed_story_clears": True},
            {"completed_story_clears": 1.5}, {"difficulty": "maniac"},
            {"linked_gba_games": ("fe6",)},
        ):
            with self.subTest(options=options), self.assertRaises(ValueError):
                draft(FE9, DraftOptions("trial-maps", 1, **options))


if __name__ == "__main__":
    unittest.main()
