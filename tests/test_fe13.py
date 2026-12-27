import itertools
import unittest
from dataclasses import replace

from fire_emblem_drafter import (
    FE13, FE13Options, draft, dual_support_bonus, pair_up_bonus, validate_awakening_marriages,
)
from fire_emblem_drafter.games.fe13.classes import base_classes, recruitment_class
from fire_emblem_drafter.games.fe13.data import BY_ID, CHILDREN, FIXED_PARENT, LORDS, MAIDEN, SPOTPASS
from fire_emblem_drafter.games.fe13.family import solve_family
from fire_emblem_drafter.games.fe13.supports import marriage_candidates, ordinary_points, pair
from fire_emblem_drafter.models import SupportBonus


def ids(result):
    return {character.id for character in result.characters}


def children(result):
    return {item.character_id: item.choices for item in result.awakening.parent_choices}


def maps(result):
    return {item.chapter.number: item for item in result.chapter_coverage}


class AwakeningTests(unittest.TestCase):
    def test_catalog_and_default_coverage(self):
        self.assertEqual(len(FE13.characters), 49)
        self.assertEqual(len(FE13.chapters), 53)
        self.assertEqual(len(SPOTPASS), 6)
        self.assertEqual(len(CHILDREN), 13)
        self.assertEqual(len(FE13.class_profiles), 49)
        result = draft(FE13, FE13Options("story", 12, seed=42))
        self.assertEqual(len(ids(result)), 12)
        self.assertTrue(ids(result) & LORDS)
        self.assertTrue(result.coverage_feasible)
        self.assertEqual(len(maps(result)), 45)
        self.assertFalse(ids(result) & SPOTPASS)
        self.assertEqual(set(maps(result)["premonition"].usable_character_ids), ids(result) & LORDS)
        self.assertNotIn("lucina", maps(result)["13"].chapter.available_character_ids)
        self.assertIn("lucina", maps(result)["14"].chapter.available_character_ids)
        self.assertIn("donnel", maps(result)["p1"].chapter.available_character_ids)
        self.assertNotIn("tiki", maps(result)["p17"].chapter.available_character_ids)

    def test_lords_and_optional_children(self):
        result = draft(FE13, FE13Options("story", 12, include_children=False, require_lords=True,
                                        lords_count_toward_size=False, required_characters=("lucina",), seed=42))
        self.assertEqual({entry.id for entry in result.free}, LORDS)
        self.assertEqual(result.team_size, 12)
        self.assertEqual(ids(result) & CHILDREN, {"lucina"})
        with self.assertRaises(ValueError):
            draft(FE13, FE13Options("story", 12, include_children=False, required_characters=("morgan",)))
        result = draft(FE13, FE13Options("story", 1, required_characters=("lissa",), require_chapter_coverage=False))
        self.assertTrue(result.coverage_feasible)
        self.assertEqual(maps(result)["premonition"].scripted_free_character_ids, ("chrom", "robin"))

    def test_parent_policies_and_full_marriage_validation(self):
        marriages = (("chrom", "sumia"), ("cordelia", "gregor"))
        result = draft(FE13, FE13Options("story", 7, parent_draft_policy="both",
                                        required_characters=("lucina", "cynthia", "severa"),
                                        required_marriages=marriages, seed=42))
        self.assertEqual(ids(result), {"chrom", "sumia", "cordelia", "gregor", "lucina", "cynthia", "severa"})
        self.assertTrue(validate_awakening_marriages(result, marriages))
        self.assertFalse(validate_awakening_marriages(result, (("sumia", "henry"),)))
        self.assertEqual(children(result)["cynthia"][0].parent_ids, ("chrom", "sumia"))
        without = draft(FE13, FE13Options("story", 2, required_characters=("chrom", "severa"), seed=42))
        self.assertNotIn("cordelia", ids(without))
        self.assertTrue(children(without)["severa"])
        fixed = draft(FE13, FE13Options("story", 3, required_characters=("chrom", "severa"),
                                       parent_draft_policy="fixed", seed=42))
        self.assertIn("cordelia", ids(fixed))
        with self.assertRaises(ValueError):
            draft(FE13, FE13Options("story", 3, required_characters=("chrom", "severa"),
                                    parent_draft_policy="both", seed=42))

    def test_parent_choices_must_extend_and_no_forced_marriage(self):
        result = draft(FE13, FE13Options("story", 5, required_characters=("chrom", "cynthia", "severa", "morgan", "lucina"),
                                        avatar_gender="male", randomize_classes=True, seed=42))
        for row in result.awakening.parent_choices:
            self.assertTrue(row.choices)
            assigned = next(a.assigned_class_id for a in result.class_assignments if a.character_id == row.character_id)
            for choice in row.choices:
                self.assertTrue(validate_awakening_marriages(result, (choice.parent_ids,), complete=False))
                self.assertIn(assigned, choice.class_ids)
        self.assertFalse(validate_awakening_marriages(result, (), complete=True))
        self.assertTrue(validate_awakening_marriages(result, (), complete=False))
        self.assertFalse(validate_awakening_marriages(result, (("cordelia", "gregor"), ("sumia", "gregor")), complete=False))
        self.assertFalse(validate_awakening_marriages(result, (("chrom", "robin"),), complete=False))
        self.assertFalse(validate_awakening_marriages(result, (("chrom",),)))

    def test_morgan_inheritance_and_siblings(self):
        result = draft(FE13, FE13Options("story", 3, required_characters=("chrom", "lucina", "morgan"),
                                       avatar_gender="female", required_marriages=(("chrom", "robin"),)))
        support = next(s for s in result.supports if s.character_ids == ("lucina", "morgan"))
        self.assertEqual(support.maximum_rank, "A")
        self.assertEqual(support.family_conditions, ((("chrom", "robin"),),))
        self.assertEqual(support.family_starting_rank, "C")
        self.assertFalse(validate_awakening_marriages(result, (("lucina", "morgan"),)))
        self.assertEqual(recruitment_class("morgan", ("olivia", "robin")), "tactician")
        self.assertIn("manakete", base_classes("morgan", "male", ("robin", "tiki")))
        self.assertIn("pegasus-knight", base_classes("noire", "male", ("gaius", "tharja")))
        self.assertNotIn("pegasus-knight", base_classes("noire", "male", ("gregor", "tharja")))
        third_generation = draft(FE13, FE13Options("story", 2, avatar_gender="male", required_characters=("chrom", "morgan"),
                                required_marriages=(("robin", "nah"), ("gregor", "nowi"), ("chrom", MAIDEN))))
        self.assertTrue(validate_awakening_marriages(third_generation, ()))
        self.assertEqual(children(third_generation)["morgan"][0].recruitment_class_id, "manakete")
        self.assertIn("p16", {c.number for c in third_generation.required_chapters})
        marriages = (("robin", "owain"), ("chrom", MAIDEN))
        chosen = {"chrom", "morgan"}
        solution = solve_family("female", set(BY_ID) - SPOTPASS, {"morgan"}, chosen, chosen, 2,
                                "any", marriages, {"morgan": "villager"})
        self.assertEqual(solution.parents("owain"), ("donnel", "lissa"))
        self.assertIsNone(solve_family("female", set(BY_ID) - SPOTPASS, {"morgan"}, chosen, chosen, 2,
                                       "any", marriages + (("lissa", "vaike"),), {"morgan": "villager"}))

    def test_seed_randomization_and_dlc_classes(self):
        options = FE13Options("story", 43, seed=0, include_dlc_classes=True, randomize_classes=True)
        result = draft(FE13, options)
        self.assertEqual(result, draft(FE13, options))
        self.assertEqual(result.drafted, draft(FE13, replace(options, randomize_classes=False)).drafted)
        special = {a.assigned_class_id for a in result.class_assignments} & {"bride", "dread-fighter"}
        self.assertEqual(special, {"bride", "dread-fighter"})
        self.assertTrue({"lost-bloodlines-2", "smash-brethren-2"} <= {c.number for c in result.required_chapters})
        canonical = draft(FE13, replace(options, randomize_classes=False))
        self.assertFalse({a.assigned_class_id for a in canonical.class_assignments} & special)
        without_dlc = draft(FE13, replace(options, include_dlc_classes=False))
        self.assertFalse({a.assigned_class_id for a in without_dlc.class_assignments} & special)
        self.assertEqual(len(ids(result)), 43)

    def test_spotpass_and_late_parents(self):
        with self.assertRaises(ValueError):
            draft(FE13, FE13Options("story", 12, required_characters=("priam",)))
        result = draft(FE13, FE13Options("story", 3, avatar_gender="male", required_characters=("chrom", "morgan", "aversa"),
                                       include_spotpass_paralogues=True, required_marriages=(("robin", "aversa"),), seed=42))
        self.assertNotIn("morgan", maps(result)["25"].chapter.available_character_ids)
        self.assertIn("morgan", maps(result)["endgame"].chapter.available_character_ids)
        self.assertNotIn("aversa", maps(result)["p22"].usable_character_ids)
        self.assertIn("p22", {chapter.number for chapter in result.required_chapters})
        self.assertEqual(len(draft(FE13, FE13Options("story", 49, include_spotpass_paralogues=True, seed=42)).drafted), 49)

    def test_bonuses(self):
        self.assertEqual(pair_up_bonus("grandmaster", "A", (25, 31, 27, 32, 33, 10, 12)), (6,7,6,7,3,1,1,0))
        self.assertEqual(pair_up_bonus("great-knight", "S"), (5,0,0,0,0,5,0,1))
        self.assertEqual(dual_support_bonus(("S", "A")), SupportBonus(hit=20, avoid=15, critical=15, critical_avoid=15))
        self.assertEqual(dual_support_bonus(()), SupportBonus())
        for args in (("missing",), ("lord", "X"), ("lord", "C", (1,))):
            with self.assertRaises(ValueError):
                pair_up_bonus(*args)
        with self.assertRaises(ValueError):
            dual_support_bonus(("X",))
        result = draft(FE13, FE13Options("story", 2, required_characters=("chrom", "sumia")))
        support = result.supports[0]
        self.assertEqual(support.point_requirements, (2,6,10,14))
        self.assertEqual(support.bonus("S"), dual_support_bonus(("S",)))

    def test_invalid_options(self):
        for delta in ({"avatar_gender": "unknown"}, {"parent_draft_policy": "one"},
                      {"route_choices": {"foo": "bar"}}, {"required_marriages": (("chrom",),)},
                      {"required_marriages": (("chrom", "cordelia"),)},
                      {"required_characters": ("chrom",), "excluded_characters": ("chrom",)},
                      {"required_characters": ("chrom", "robin"), "team_size": 1}):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                draft(FE13, replace(FE13Options("story", 12), **delta))


class MarriageMatchingOracleTests(unittest.TestCase):
    def test_matching_against_exhaustive_combinations(self):
        available = {"chrom", "robin", "lucina", "cynthia", "severa", "owain", "sumia", "cordelia", "lissa", "gaius", "frederick"}
        for count in range(4):
            for selected in itertools.combinations(("cynthia", "severa", "owain"), count):
                fixed = {FIXED_PARENT[child] for child in selected} | {"chrom"}
                candidates = {unit: marriage_candidates(unit, "male", available) + ((MAIDEN,) if unit == "chrom" else ())
                              for unit in fixed}
                # Enumerate unique spouse selections, allowing Chrom to fulfill
                # both his own and Sumia's obligation with the same marriage.
                for forced in ((), (("chrom", "sumia"),), (("gaius", "cordelia"),)):
                    possible = False
                    for combination in itertools.product(*[candidates[unit] for unit in sorted(fixed)]):
                        pairs = {pair(unit, partner) for unit, partner in zip(sorted(fixed), combination)} | {pair(*m) for m in forced}
                        if len(set(itertools.chain.from_iterable(pairs))) == 2 * len(pairs):
                            possible = True
                            break
                    result = solve_family("male", available, set(selected), set(selected), available, len(available),
                                          "any", forced)
                    self.assertEqual(result is not None, possible, (selected, forced))
