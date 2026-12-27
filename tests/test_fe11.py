import itertools
import random
import unittest
from dataclasses import replace

from fire_emblem_drafter import FE10, FE11, DraftOptions, draft
from fire_emblem_drafter.games.fe11.classes import _matching, family_limits
from fire_emblem_drafter.games.fe11.data import CHAPTER_ORDER, PROLOGUE_COMPANIONS, RECRUITMENT
from fire_emblem_drafter.models import SupportBonus


def covered_maps(result):
    return {coverage.chapter.number: coverage for coverage in result.chapter_coverage}


def character_ids(result):
    return {character.id for character in result.characters}


class FE11DataTests(unittest.TestCase):
    def test_roster_and_campaigns(self):
        self.assertEqual(len(FE11.characters), 59)
        self.assertEqual(len(FE11.supports), 126)
        self.assertEqual(len(FE11.classes), 30)
        self.assertEqual(len(FE11.class_profiles), 59)
        self.assertEqual(sum(c.campaign == "normal" for c in FE11.chapters), 34)
        self.assertEqual(sum(c.campaign == "hard" for c in FE11.chapters), 30)
        normal = {c.number: set(c.available_character_ids) for c in FE11.chapters if c.campaign == "normal"}
        hard = {c.number: set(c.available_character_ids) for c in FE11.chapters if c.campaign == "hard"}
        self.assertEqual(normal["p1"], {"marth"})
        self.assertEqual(normal["p2"], {"marth", "abel", "frey"})
        self.assertEqual(normal["p3"], {"marth", "abel", "frey", "cain", "jagen"})
        self.assertIn("gordin", normal["p4"])
        self.assertNotIn("draug", normal["p4"])
        self.assertNotIn("norne", normal["p4"])
        self.assertTrue({"draug", "norne"} <= normal["1"])
        self.assertFalse({"frey", "norne"} & hard["endgame"])
        self.assertNotIn("horace", hard["12x"])
        self.assertIn("horace", hard["13"])
        self.assertNotIn("etzel", hard["17x"])
        self.assertIn("etzel", hard["18"])
        self.assertNotIn("ymir", hard["20x"])
        self.assertIn("ymir", hard["21"])
        self.assertNotIn("nagi", hard["24x"])
        self.assertIn("nagi", hard["endgame"])

    def test_class_families_and_validation(self):
        self.assertEqual(family_limits("3"), {})
        self.assertEqual(family_limits("4")["mage"], 1)
        self.assertEqual(family_limits("5")["mage"], 2)
        self.assertEqual(family_limits("6x")["cavalier"], 8)
        self.assertEqual(family_limits("24")["knight"], 7)
        self.assertEqual(family_limits("endgame")["healer"], 6)
        caps = [family_limits(number) for number in CHAPTER_ORDER if CHAPTER_ORDER[number] >= CHAPTER_ORDER["4"]]
        for previous, following in zip(caps, caps[1:]):
            self.assertTrue(all(previous[family] <= following[family] for family in previous))
        with self.assertRaisesRegex(ValueError, "IDs must be unique"):
            replace(FE11, classes=FE11.classes + (FE11.classes[0],))
        with self.assertRaisesRegex(ValueError, "Each character needs"):
            replace(FE11, class_profiles=FE11.class_profiles[:-1])
        with self.assertRaisesRegex(ValueError, "Invalid class profile"):
            replace(FE11, class_profiles=(replace(FE11.class_profiles[0], canon_class_id="missing"),)
                    + FE11.class_profiles[1:])
        with self.assertRaisesRegex(ValueError, "Unknown promotion"):
            replace(FE11, classes=(replace(FE11.classes[0], promotion_class_id="missing"),)
                    + FE11.classes[1:])

    def test_directed_support_data(self):
        supports = {s.character_ids: s for s in FE11.supports}
        self.assertEqual(len(supports), 126)
        self.assertTrue(all(s.directional and s.affinities == ("", "") for s in supports.values()))
        self.assertIn(("frey", "marth"), supports)
        self.assertNotIn(("marth", "frey"), supports)
        pair = supports[("marth", "caeda")]
        self.assertEqual(pair.starting_points, 4)
        self.assertEqual(pair.chapter_requirements, (5, 8, 13))
        self.assertEqual(pair.bonus("C"), SupportBonus(hit=5, avoid=5))
        self.assertEqual(pair.bonus("B"), SupportBonus(hit=10, avoid=10))
        self.assertEqual(pair.bonus("A"), SupportBonus(hit=10, avoid=10, critical=5, critical_avoid=5))
        self.assertIn(("caeda", "marth"), supports)
        self.assertEqual(supports[("julian", "lena")].starting_rank, "C")
        self.assertEqual(supports[("lena", "julian")].starting_rank, "")


class FE11DraftTests(unittest.TestCase):
    def test_normal_canon_and_hard_randomized(self):
        for campaign, map_count in (("normal", 29), ("hard", 25)):
            for seed in range(5):
                with self.subTest(campaign=campaign, seed=seed):
                    canon = draft(FE11, DraftOptions(campaign, 12, seed=seed))
                    options = DraftOptions(campaign, 12, randomize_classes=True, seed=seed)
                    randomized = draft(FE11, options)
                    self.assertEqual(randomized, draft(FE11, options))
                    self.assertEqual(canon.drafted, randomized.drafted)
                    self.assertEqual(canon.prologue_casualties, randomized.prologue_casualties)
                    self.assertEqual(canon.chapter_coverage, randomized.chapter_coverage)
                    self.assertEqual(len(canon.chapter_coverage), map_count)
                    self.assertTrue(all(c.covered for c in randomized.chapter_coverage if c.coverage_required))
                    self.assertTrue(all(a.assigned_class_id == a.canon_class_id for a in canon.class_assignments))
                    self.assert_classes_legal(randomized)
        self.assertTrue(any(a.assigned_class_id != a.canon_class_id for a in randomized.class_assignments))

    def assert_classes_legal(self, result):
        catalog = {c.id: c for c in FE11.classes}
        profiles = {p.character_id: p for p in FE11.class_profiles}
        self.assertEqual({a.character_id for a in result.class_assignments}, character_ids(result))
        for assignment in result.class_assignments:
            chosen = catalog[assignment.assigned_class_id]
            profile = profiles[assignment.character_id]
            canon = catalog[profile.canon_class_id]
            self.assertEqual(chosen.tier, canon.tier)
            self.assertEqual(assignment.promotion_class_id, chosen.promotion_class_id)
            if assignment.earliest_reclass_chapter_id:
                self.assertIn(profile.reclass_set, chosen.reclass_sets)
                start = assignment.earliest_reclass_chapter_id.split(":")[1]
                self.assertGreaterEqual(CHAPTER_ORDER[start], CHAPTER_ORDER["4"])
            else:
                self.assertEqual(chosen.id, canon.id)
        for coverage in result.chapter_coverage:
            number = coverage.chapter.number
            caps = family_limits(number)
            if not caps:
                continue
            for family, maximum in caps.items():
                count = sum(
                    catalog[a.assigned_class_id].family_id == family
                    and bool(a.earliest_reclass_chapter_id)
                    and CHAPTER_ORDER[a.earliest_reclass_chapter_id.split(":")[1]] <= CHAPTER_ORDER[number]
                    for a in result.class_assignments
                )
                self.assertLessEqual(count, maximum, (result.campaign, number, family))

    def test_class_tiers_promotion_and_preparation_timing(self):
        result = draft(FE11, DraftOptions("hard", 16, randomize_classes=True,
            required_characters=("merric", "wolf", "sedgar", "caeda", "midia", "elice", "gotoh",
                                 "marth", "julian", "bantu", "jake", "xane"), seed=99))
        self.assert_classes_legal(result)
        by_id = {a.character_id: a for a in result.class_assignments}
        for unit in ("marth", "julian", "bantu", "jake", "xane", "gotoh"):
            self.assertEqual(by_id[unit].assigned_class_id, by_id[unit].canon_class_id)
            self.assertEqual(by_id[unit].earliest_reclass_chapter_id, "")
        self.assertEqual(by_id["merric"].earliest_reclass_chapter_id, "hard:5")
        self.assertEqual(by_id["wolf"].earliest_reclass_chapter_id, "hard:6")
        self.assertEqual(by_id["midia"].earliest_reclass_chapter_id, "hard:13")
        self.assertEqual(by_id["elice"].earliest_reclass_chapter_id, "hard:24")
        for unit in ("wolf", "sedgar", "midia"):
            self.assertEqual(by_id[unit].promotion_class_id, "")
        canon = draft(FE11, DraftOptions("hard", 1, required_characters=("caeda",)))
        self.assertEqual(canon.class_assignments[0].promotion_class_id, "dracoknight")

    def test_prologue_casualty_constraints(self):
        result = draft(FE11, DraftOptions("normal", 12, required_characters=("frey", "norne"), seed=42))
        casualties = result.prologue_casualties
        losses = {casualties.decoy_character_id, *casualties.additional_loss_character_ids}
        self.assertEqual(len(losses), 2)
        self.assertTrue(losses <= PROLOGUE_COMPANIONS - character_ids(result))
        self.assertFalse(losses & set(covered_maps(result)["1"].chapter.available_character_ids))
        self.assertEqual(covered_maps(result)["p1"].scripted_free_character_ids, ("marth",))
        for required in (tuple(sorted(PROLOGUE_COMPANIONS)),
                         ("norne", "frey", "abel", "cain", "jagen")):
            with self.assertRaisesRegex(ValueError, "No legal Shadow Dragon team"):
                draft(FE11, DraftOptions("normal", 12, required_characters=required))
        for unit in ("frey", "norne"):
            with self.assertRaises(ValueError):
                draft(FE11, DraftOptions("hard", 12, required_characters=(unit,)))
        result = draft(FE11, DraftOptions("normal", 12, excluded_characters=("marth",), seed=42))
        self.assertTrue(result.coverage_feasible)
        self.assertNotIn("marth", character_ids(result))

    def test_gaiden_opt_in_and_finale(self):
        recruits = ("athena", "horace", "etzel", "ymir", "nagi")
        for unit in recruits:
            with self.assertRaises(ValueError):
                draft(FE11, DraftOptions("hard", 12, required_characters=(unit,)))
        result = draft(FE11, DraftOptions("hard", 15, include_gaidens=True, randomize_classes=True,
            required_characters=recruits, seed=42))
        self.assertEqual({c.number for c in result.required_chapters}, {"6x", "12x", "17x", "20x", "24x"})
        self.assertFalse({"tiki", "gotoh"} & character_ids(result))
        maps = covered_maps(result)
        self.assertIn("athena", maps["6x"].usable_character_ids)
        self.assertNotIn("horace", maps["12x"].usable_character_ids)
        self.assertNotIn("etzel", maps["17x"].usable_character_ids)
        self.assertNotIn("ymir", maps["20x"].usable_character_ids)
        self.assertNotIn("nagi", maps["24x"].usable_character_ids)
        self.assertIn("nagi", maps["endgame"].usable_character_ids)
        self.assert_classes_legal(result)
        for pair in (("nagi", "tiki"), ("nagi", "gotoh"), ("arran", "samson")):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                draft(FE11, DraftOptions("hard", 12, include_gaidens=True, required_characters=pair))
        result = draft(FE11, DraftOptions("hard", 12, required_characters=("gotoh", "tiki"), seed=42))
        self.assertNotIn("24x", covered_maps(result))
        self.assertTrue(next(route for route in result.routes if route.id == "finale").required)

    def test_survivor_limit_counts_undrafted_marth_and_protected_recruiters(self):
        early = tuple(unit for unit, number in RECRUITMENT["hard"].items()
                      if CHAPTER_ORDER[number] <= CHAPTER_ORDER["6"] and unit not in ("marth", "caeda"))
        selected = early[:14] + ("athena", "marth")
        result = draft(FE11, DraftOptions("hard", 16, include_gaidens=True,
                                          required_characters=selected, seed=1))
        self.assertIn("6x", covered_maps(result))
        # Fifteen early drafted units plus the undrafted mandatory Marth
        # cannot enter Chapter 6x.
        with self.assertRaises(ValueError):
            draft(FE11, DraftOptions("hard", 16, include_gaidens=True,
                required_characters=early[:15] + ("athena",), require_chapter_coverage=False))
        # Roger needs Caeda in Chapter 8, so she occupies a survivor slot at
        # Chapter 6x even if undrafted.
        with self.assertRaises(ValueError):
            draft(FE11, DraftOptions("hard", 16, include_gaidens=True,
                required_characters=early[:14] + ("athena", "roger"), require_chapter_coverage=False))
        result = draft(FE11, DraftOptions("hard", 15, include_gaidens=True,
            required_characters=early[:13] + ("athena", "roger"), require_chapter_coverage=False))
        self.assertIn("6x", covered_maps(result))

    def test_required_and_optional_routes(self):
        result = draft(FE11, DraftOptions("hard", 1, require_lords=True, include_gaidens=True))
        self.assertEqual(result.required_chapters, ())
        self.assertTrue(all(coverage.covered for coverage in result.chapter_coverage if coverage.coverage_required))
        self.assertEqual(len(result.chapter_coverage), 30)
        result = draft(FE11, DraftOptions("hard", 1, require_lords=True, include_gaidens=True,
                                        route_choices={"finale": "nagi"}))
        self.assertEqual([c.number for c in result.required_chapters], ["24x"])
        result = draft(FE11, DraftOptions("normal", 0, require_lords=True, lords_count_toward_size=False))
        self.assertEqual([entry.id for entry in result.free], ["marth"])
        self.assertTrue(all(c.covered for c in result.chapter_coverage if c.coverage_required))

    def test_support_maximum_rank_depends_on_reachable_maps(self):
        result = draft(FE11, DraftOptions("hard", 3, required_characters=("marth", "elice", "gotoh")))
        pairs = {support.character_ids: support for support in result.supports}
        self.assertEqual(pairs[("marth", "elice")].starting_rank, "C")
        self.assertEqual(pairs[("marth", "elice")].maximum_rank, "B")
        self.assertEqual(pairs[("gotoh", "marth")].maximum_rank, "C")
        self.assertTrue(all(s.directional for s in result.supports))

    def test_large_class_drafts_and_gating(self):
        for campaign, size in (("hard", 51), ("normal", 51)):
            result = draft(FE11, DraftOptions(campaign, size, randomize_classes=True, seed=3))
            self.assert_classes_legal(result)
        for options in (
            DraftOptions("hard", 12, route_choices={"missing": "nagi"}),
            DraftOptions("hard", 12, route_choices={"finale": "nagi"}),
            DraftOptions("hard", 12, include_lyn=True),
            DraftOptions("hard", 12, include_tower=True),
        ):
            with self.assertRaises(ValueError):
                draft(FE11, options)
        with self.assertRaises(ValueError):
            draft(FE10, DraftOptions("story", 12, randomize_classes=True))


class ClassMatchingOracleTests(unittest.TestCase):
    def test_augmenting_paths_against_exhaustive_matching(self):
        rng = random.Random(936)
        slots = [("a", 0), ("a", 1), ("b", 0), ("c", 0)]
        for case in range(200):
            candidates = {
                str(unit): set(rng.sample(slots, rng.randrange(len(slots) + 1)))
                for unit in range(rng.randrange(1, 5))
            }
            possible = any(all(slot in candidates[unit] for unit, slot in zip(candidates, permutation))
                           for permutation in itertools.permutations(slots, len(candidates)))
            result = _matching(candidates, random.Random(case))
            with self.subTest(case=case, candidates=candidates):
                self.assertEqual(result is not None, possible)
                if result is not None:
                    self.assertEqual(set(result), set(candidates))
                    self.assertEqual(len(set(result.values())), len(result))
                    self.assertTrue(all(slot in candidates[unit] for unit, slot in result.items()))
