import unittest
from dataclasses import replace
from random import Random

from fire_emblem_drafter import FE15, FE15Options, FE16, FE16Options, draft
from fire_emblem_drafter.games.fe16.classes import CLASS_BY_ID, CINDERED_CLASSES, class_path
from fire_emblem_drafter.games.fe16.data import AM, CF, SS, VW, CINDERED, STORY_CAMPAIGNS, UNIT_IDS
from fire_emblem_drafter.games.fe16.recruitment import available, enabled_recruits, recruitment


class ThreeHousesTests(unittest.TestCase):
    def test_rosters_and_coverage(self):
        self.assertEqual(len(FE16.characters), 40)
        self.assertEqual(len(FE16.supports), 262)
        for route, size, maps in ((CF, 26, 19), (SS, 28, 22), (AM, 31, 23), (VW, 29, 23), (CINDERED, 11, 7)):
            with self.subTest(route=route):
                options = FE16Options(route, size, require_lords=True, seed=42)
                result = draft(FE16, options)
                self.assertEqual(result.team_size, size)
                self.assertTrue(result.coverage_feasible)
                self.assertEqual(len([r for r in result.chapter_coverage if not r.chapter.optional]), maps)
                self.assertEqual(len(result.three_houses.class_paths), size)

    def test_random_campaign(self):
        options = FE16Options("random", 12, randomize_classes=True, seed=42)
        result = draft(FE16, options)
        self.assertIn(result.campaign, STORY_CAMPAIGNS)
        self.assertEqual(result, draft(FE16, replace(options, campaign=result.campaign)))
        self.assertEqual(draft(FE16, replace(options, required_characters=("edelgard",))).campaign, CF)
        self.assertEqual(draft(FE16, replace(options, team_size=8, campaign_pool=(CINDERED,))).campaign, CINDERED)
        for seed in range(10):
            self.assertIn(draft(FE16, replace(options, seed=seed)).campaign, STORY_CAMPAIGNS)
        with self.assertRaisesRegex(ValueError, "No compatible"):
            draft(FE16, replace(options, required_characters=("edelgard", "dimitri")))

    def test_coverage_and_free_lords(self):
        options = FE16Options(AM, 1, required_characters=("dimitri",), excluded_characters=("byleth",), seed=42)
        with self.assertRaisesRegex(ValueError, "covers every"):
            draft(FE16, options)
        self.assertFalse(draft(FE16, replace(options, require_chapter_coverage=False)).coverage_feasible)
        self.assertTrue(draft(FE16, replace(options, team_size=2, required_characters=("dimitri", "felix"))).coverage_feasible)
        without_byleth = draft(FE16, FE16Options(SS, 5, excluded_characters=("byleth",), seed=42))
        self.assertTrue(without_byleth.coverage_feasible)
        result = draft(FE16, FE16Options(SS, 4, require_lords=True, lords_count_toward_size=False, seed=42))
        self.assertEqual({entry.id for entry in result.free}, {"byleth", "seteth"})
        self.assertEqual(result.team_size, 4)

    def test_recruitment_critical_map_and_absences(self):
        result = draft(FE16, FE16Options(AM, 8, required_characters=("dedue",), seed=42))
        self.assertEqual(len(result.required_chapters), 1)
        self.assertIn("war-for-the-weak", result.required_chapters[0].id)
        self.assertTrue(all(row.covered for row in result.chapter_coverage if row.coverage_required))
        for unit, route, first, last in (("dedue", AM, 13, 15), ("ashe", SS, 13, 15), ("lorenz", AM, 13, 16)):
            recruit = recruitment(unit, route, "male")
            for chapter in range(first, last + 1):
                self.assertFalse(available(unit, recruit, route, chapter))
            self.assertTrue(available(unit, recruit, route, last + 1))
        self.assertTrue(available("gilbert", recruitment("gilbert", AM, "male"), AM, 13))
        self.assertFalse(available("petra", recruitment("petra", AM, "male"), AM, 13))

    def test_recruitment_thresholds(self):
        felix = recruitment("felix", CF, "male")
        self.assertEqual((felix.stat, felix.skill), ("speed", "sword"))
        thresholds = {row.support_rank: row for row in felix.thresholds}
        self.assertEqual((thresholds["none"].stat_value, thresholds["none"].skill_rank), (15, "B+"))
        self.assertEqual((thresholds["B"].stat_value, thresholds["B"].skill_rank), (6, "D+"))
        for unit in ("ferdinand", "caspar"):
            self.assertNotIn("B", {row.support_rank for row in recruitment(unit, AM, "male").thresholds})
        self.assertEqual(next(row.earliest_chapter for row in recruitment("leonie", AM, "male").thresholds if row.support_rank == "B"), 10)
        hilda = recruitment("hilda", SS, "female")
        self.assertEqual(hilda.recruitment_classes, ((12, 12, "brigand"),))
        self.assertIsNone(recruitment("hilda", CF, "male"))
        self.assertEqual(recruitment("sylvain", CF, "female").method, "talk")
        self.assertEqual(recruitment("sylvain", CF, "male").method, "student")
        self.assertEqual(recruitment("catherine", SS, "male").earliest_chapter, 12)
        self.assertEqual(recruitment("lysithea", CF, "male").alternate_chapter, 14)

    def test_dlc_progress_and_dancer(self):
        options = FE16Options(AM, 8, include_ashen_wolves=True, cindered_shadows_cleared_chapters=2, seed=42)
        for progress, expected in ((0, set()), (2, {"constance"}), (4, {"constance", "balthus"}),
                                   (5, {"constance", "balthus", "hapi"}), (6, {"constance", "balthus", "hapi", "yuri"})):
            recruits = enabled_recruits(AM, "female", replace(options, cindered_shadows_cleared_chapters=progress), UNIT_IDS)
            self.assertEqual(set(recruits) & {"constance", "balthus", "hapi", "yuri"}, expected)
        result = draft(FE16, replace(options, dancer_character_id="petra", randomize_classes=True))
        paths = {row.character_id: row for row in result.three_houses.class_paths}
        self.assertEqual(result.three_houses.dancer_character_id, "petra")
        self.assertEqual(paths["petra"].final_class_id, "dancer")
        self.assertEqual(sum(row.final_class_id == "dancer" for row in paths.values()), 1)
        self.assertEqual(next(row.latest_chapter for row in result.three_houses.recruitments if row.character_id == "petra"), 9)
        for route, unit in ((SS, "hilda"), (CF, "flayn"), (AM, "hanneman")):
            with self.assertRaisesRegex(ValueError, "White Heron"):
                draft(FE16, FE16Options(route, 8, dancer_character_id=unit))
        result = draft(FE16, FE16Options(AM, 8, randomize_dancer=True, seed=42))
        self.assertTrue(result.three_houses.dancer_character_id)

    def test_class_paths_and_fixed_side_story(self):
        for gender in ("male", "female"):
            for unit in UNIT_IDS:
                for seed in range(3):
                    _, path = class_path(unit, gender, FE16Options(AM, 8, randomize_classes=True, include_dlc_classes=True),
                                         Random(seed), "")
                    self.assertIn(path.final_class_id, CLASS_BY_ID)
                    self.assertTrue(path.certifications or path.final_class_id == path.recruitment_class_id)
                    if path.certifications:
                        self.assertEqual(path.certifications[-1].class_id, path.final_class_id)
                    for cert in path.certifications:
                        self.assertTrue(set(rank.skill for rank in cert.requirements) <= set(rank.skill for rank in path.skill_targets))
            options = FE16Options(AM, 8, avatar_gender=gender, required_characters=("dimitri", "byleth", "lysithea"), seed=42)
            paths = {row.character_id: row for row in draft(FE16, options).three_houses.class_paths}
            self.assertEqual(paths["byleth"].final_class_id, "enlightened-one")
            self.assertEqual(paths["dimitri"].final_class_id, "great-lord")
            self.assertTrue(any(row.name == "Warp" and row.rank == "B" for row in paths["lysithea"].learnset))
        result = draft(FE16, FE16Options(CINDERED, 11, randomize_classes=True, seed=42))
        for path in result.three_houses.class_paths:
            self.assertIn(path.final_class_id, CINDERED_CLASSES[path.character_id])
            self.assertTrue(path.fixed_skill_ranks)
            self.assertFalse(path.certifications)
        self.assertTrue(all(not pair.ranks for pair in result.supports))

    def test_support_bonuses_and_s_options(self):
        result = draft(FE16, FE16Options(AM, 5, required_characters=("felix", "sylvain", "dimitri", "byleth"),
                                       avatar_gender="female", seed=42))
        pair = next(pair for pair in result.supports if set(pair.character_ids) == {"felix", "sylvain"})
        self.assertEqual((pair.bonus("A").attack, pair.bonus("A").hit, pair.bonus("A").avoid), (3, 10, 10))
        self.assertEqual((pair.gambit_bonus("A").attack, pair.gambit_bonus("A").hit), (4, 20))
        self.assertEqual(pair.adjutant_bonus("A", "guard").damage_reduction_percent, 40)
        self.assertEqual(pair.adjutant_bonus("A", "attack").follow_up_percent, 40)
        self.assertEqual(pair.adjutant_bonus("A", "heal").heals_per_battle, 4)
        with self.assertRaises(ValueError):
            pair.adjutant_bonus("A", "other")
        with self.assertRaises(ValueError):
            pair.bonus("S")
        self.assertIn("dimitri", result.three_houses.s_support_character_ids)
        male = draft(FE16, FE16Options(AM, 5, required_characters=("dimitri",), avatar_gender="male", seed=42))
        self.assertNotIn("dimitri", male.three_houses.s_support_character_ids)

    def test_invalid_options(self):
        for options in (FE16Options(AM, 8, campaign_pool=(AM,)), FE16Options("random", 8, campaign_pool=()),
                        FE16Options("random", 8, campaign_pool=("invalid",)), FE16Options(AM, 8, avatar_gender="other"),
                        FE16Options(AM, 8, cindered_shadows_cleared_chapters=True),
                        FE16Options(CINDERED, 8, include_dlc_classes=True), FE16Options(CINDERED, 8, randomize_dancer=True),
                        FE16Options(AM, 8, required_characters=("edelgard",)),
                        FE16Options(CF, 8, required_characters=("byleth",), excluded_characters=("byleth",)),
                        FE16Options(AM, 8, route_choices={"wrong": "wrong"})):
            with self.subTest(options=options), self.assertRaises(ValueError):
                draft(FE16, options)
        self.assertEqual(draft(FE15, FE15Options("random", 8, seed=42)).campaign, "story")
