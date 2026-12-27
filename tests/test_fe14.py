import itertools
import unittest
from dataclasses import replace

from fire_emblem_drafter import FE14, FE14Options, draft, validate_fates_relationships
from fire_emblem_drafter.games.fe14.class_access import ClassAccess
from fire_emblem_drafter.games.fe14.classes import borrowed_family, child_sets, class_paths, extra_classes, innate_sets
from fire_emblem_drafter.games.fe14.data import RECRUITMENT
from fire_emblem_drafter.games.fe14.relationships import FamilySolver, RelationshipChoice, pair


class FatesTests(unittest.TestCase):
    def test_campaigns_and_coverage(self):
        for campaign in FE14.campaigns:
            with self.subTest(campaign=campaign):
                result = draft(FE14, FE14Options(campaign, 12, seed=42))
                self.assertEqual(result.team_size, 12)
                self.assertTrue(result.coverage_feasible)
                self.assertEqual(next(row for row in result.chapter_coverage if row.chapter.number == "0").scripted_free_character_ids, ("corrin",))
                self.assertTrue(all(row.covered for row in result.chapter_coverage if row.coverage_required))
                self.assertEqual(29, sum(not report.chapter.optional for report in result.chapter_coverage))
                self.assertTrue(validate_fates_relationships(result, complete=False))
        result = draft(FE14, FE14Options("conquest", 4, require_lords=True,
                                         lords_count_toward_size=False, seed=42))
        self.assertEqual(("corrin",), tuple(entry.id for entry in result.free))
        restricted = next(report for report in result.chapter_coverage if report.chapter.number == "15")
        self.assertEqual(set(restricted.chapter.available_character_ids), {"corrin", "azura", "gunter"})
        chapter_four = next(report.chapter for report in result.chapter_coverage if report.chapter.number == "4")
        self.assertIn("rinkah", chapter_four.free_guest_character_ids)

    def test_gender_and_survival(self):
        for gender, early, late in (("male", "felicia", "jakob"), ("female", "jakob", "felicia")):
            result = draft(FE14, FE14Options("birthright", 5, avatar_gender=gender, seed=42,
                                             required_characters=("kaze", "midori", early, late)))
            maps = {report.chapter.number: report.usable_character_ids for report in result.chapter_coverage}
            self.assertIn(early, maps["2"])
            self.assertNotIn(late, maps["2"])
            self.assertNotIn(late, maps["15"])
            self.assertIn(late, maps["16"])
            self.assertNotIn("midori", maps["15"])
            self.assertIn("midori", maps["16"])
            self.assertIn("6x", {chapter.number for chapter in result.required_chapters})
            self.assertIn("kaze", dict(result.fates.recruitment_requirements))
        with self.assertRaises(ValueError):
            draft(FE14, FE14Options("revelation", 3, required_characters=("scarlet",)))

    def test_route_and_castle_recruitment(self):
        options = FE14Options("conquest", 3, required_characters=("shura", "flora"), seed=42)
        result = draft(FE14, options)
        self.assertEqual(("spare",), tuple(choice.id for choice in result.routes[0].compatible_choices))
        self.assertIn("flora", dict(result.fates.recruitment_requirements))
        with self.assertRaises(ValueError):
            draft(FE14, replace(options, route_choices={"shura": "kill"}))
        result = draft(FE14, FE14Options("conquest", 1, required_characters=("corrin",),
                                         route_choices={"shura": "kill"}))
        self.assertEqual("kill", result.routes[0].compatible_choices[0].id)
        result = draft(FE14, FE14Options("revelation", 3, required_characters=("gunter", "corrin", "fuga"),
                                         seed=42))
        self.assertFalse(any("gunter" in support.character_ids for support in result.supports))
        self.assertNotIn("gunter", next(report.usable_character_ids for report in result.chapter_coverage
                                        if report.chapter.number == "26"))

    def test_joint_marriages_and_child_policy(self):
        options = FE14Options("birthright", 5, required_characters=("corrin", "kana", "shigure", "silas", "azura"),
                              avatar_gender="male", parent_draft_policy="both",
                              required_marriages=(("corrin", "azura"),), seed=42)
        result = draft(FE14, options)
        self.assertTrue(validate_fates_relationships(result))
        self.assertFalse(validate_fates_relationships(result, (("silas", "azura"),)))
        self.assertFalse(validate_fates_relationships(result, (("kana", "shigure"),)))
        self.assertTrue(validate_fates_relationships(result, friendships=(("corrin", "silas"),)))
        with self.assertRaises(ValueError):
            draft(FE14, replace(options, required_marriages=(("corrin", "niles"),)))
        # Male Corrin and Niles can S-support, but neither child is produced.
        options = FE14Options("conquest", 2, required_characters=("corrin", "niles"),
                              avatar_gender="male", required_marriages=(("corrin", "niles"),))
        self.assertTrue(validate_fates_relationships(draft(FE14, options)))
        with self.assertRaises(ValueError):
            draft(FE14, replace(options, team_size=3, required_characters=("corrin", "niles", "nina")))

    def test_friendship_and_class_sources(self):
        selected = {"corrin", "hinoka", "azura", "ryoma", "saizo", "silas", "jakob"}
        solver = FamilySolver("birthright", "female", set(RECRUITMENT["birthright"]),
                              selected, selected, len(selected), "any")
        access = ClassAccess(solver, "samurai", selected, True, True, 1, False)
        self.assertEqual(borrowed_family(("sky-knight",), ("songstress", "sky-knight")), "troubadour")
        self.assertIn(RelationshipChoice(friendships=(("hinoka", "azura"),)),
                      access.paths("hinoka")[("troubadour", "strategist")])
        self.assertIn(RelationshipChoice(marriages=(("corrin", "ryoma"),)),
                      access.paths("ryoma")[("hero", "")])
        without = ClassAccess(solver, "samurai", selected - {"azura"}, True, True, 1, False)
        self.assertNotIn(RelationshipChoice(friendships=(("hinoka", "azura"),)),
                         without.paths("hinoka")[("troubadour", "strategist")])
        self.assertIsNotNone(solver.solve(friendships=(("saizo", "ryoma"), ("ryoma", "silas"))))
        self.assertIsNone(solver.solve(friendships=(("ryoma", "saizo"), ("ryoma", "silas"))))
        self.assertIn(("nohr-prince", "hoshido-noble"), class_paths("corrin", ["nohr-prince"], False, "birthright"))
        self.assertNotIn(("nohr-prince", "hoshido-noble"), class_paths("corrin", ["nohr-prince"], False, "conquest"))
        self.assertEqual(2, extra_classes(False, 2, False)["dread-fighter"])
        self.assertNotIn("dark-falcon", extra_classes(False, 2, False))
        self.assertEqual(1, extra_classes(False, 1, True)["lodestar"])
        self.assertNotIn("great-lord", extra_classes(False, 1, True))

    def test_parallel_and_royal_inheritance(self):
        def inherited(child, father, mother, talent="samurai"):
            return child_sets(child, (father, mother), talent, lambda unit: innate_sets(unit, talent))
        self.assertEqual(("sky-knight", "troubadour", "wyvern-rider"),
                         inherited("shigure", "jakob", "azura"))
        self.assertEqual(("outlaw", "dark-mage", "diviner"), inherited("nina", "niles", "nyx"))
        self.assertEqual(("cavalier", "mercenary", "nohr-prince"), inherited("sophie", "silas", "corrin"))
        self.assertEqual(("nohr-prince", "samurai", "mercenary"), inherited("kana", "ryoma", "corrin"))

    def test_conditional_class_and_support_results(self):
        options = FE14Options("revelation", 12, required_characters=("corrin", "shiro", "ryoma", "azura"),
                              avatar_gender="female", avatar_talent="samurai", randomize_classes=True,
                              include_partner_seals=True, include_friendship_seals=True, seed=42)
        result = draft(FE14, options)
        self.assertTrue(validate_fates_relationships(result, complete=False))
        self.assertFalse(validate_fates_relationships(result, (("ryoma", "xander"),)))
        for item in result.fates.class_requirements:
            self.assertTrue(item.choices)
            for choice in item.choices:
                self.assertTrue(validate_fates_relationships(result, choice.marriages, choice.friendships,
                                                              complete=False))
                self.assertTrue(all(set(friend) <= {character.id for character in result.characters}
                                    for friend in choice.friendships))
        support = next(support for support in result.supports if support.character_ids == ("corrin", "azura"))
        self.assertEqual((2, 5, 9), support.point_requirements)
        self.assertEqual(10, support.bonus("C").hit)
        self.assertEqual(8, len(support.guard_bonus("songstress", "A")))
        self.assertFalse(validate_fates_relationships(result, (("corrin",),)))
        with self.assertRaises(ValueError):
            support.bonus("S")

    def test_matching_oracle(self):
        available = {"corrin", "silas", "jakob", "felicia", "azura", "mozu", "dwyer", "sophie", "shigure"}
        selected = {"dwyer", "sophie", "shigure"}
        solver = FamilySolver("birthright", "male", available, selected, selected, 3, "any")
        candidates = [solver.candidates(child) for child in sorted(selected)]
        for required in ((), (pair("silas", "azura"),), (pair("jakob", "azura"),),
                         (pair("corrin", "azura"),)):
            exhaustive = False
            for variant in itertools.product(*candidates):
                marriages = set(variant) | set(required)
                flat = [unit for marriage in marriages for unit in marriage]
                if len(flat) == len(set(flat)):
                    exhaustive = True
                    break
            self.assertEqual(exhaustive, solver.solve(required) is not None)

    def test_invalid_options(self):
        options = FE14Options("birthright", 4)
        for changes in ({"avatar_gender": "unknown"}, {"avatar_talent": "songstress"},
                        {"lord_scope": "unknown"}, {"parent_draft_policy": "unknown"},
                        {"owned_campaign_count": 0}, {"route_choices": {"shura": "kill"}},
                        {"required_marriages": (("corrin",),)}, {"require_lords": True, "excluded_characters": ("corrin",)},
                        {"include_children": False, "required_characters": ("kana",)}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                draft(FE14, replace(options, **changes))

    def test_third_generation_and_required_friendship(self):
        result = draft(FE14, FE14Options("birthright", 7, avatar_gender="female", avatar_talent="archer",
                                        required_characters=("corrin", "kana", "shiro", "ryoma", "kagero", "hinoka", "azura"),
                                        required_marriages=(("corrin", "shiro"), ("ryoma", "kagero")),
                                        required_friendships=(("hinoka", "azura"),),
                                        parent_draft_policy="both", randomize_classes=True,
                                        include_friendship_seals=True, seed=7))
        kana = next(item for item in result.fates.parent_choices if item.character_id == "kana")
        self.assertEqual((("kagero", "ryoma"),), kana.choices[0].grandparent_choices)
        self.assertTrue(validate_fates_relationships(result, complete=False))
        self.assertFalse(validate_fates_relationships(result, friendships=(("hinoka", "corrin"),)))
        self.assertTrue(any(choice.marriages == (("corrin", "shiro"), ("kagero", "ryoma"))
                            for support in result.supports if support.character_ids[1] == "kana"
                            for choice in support.bonus_choices))

    def test_coverage_disable_and_dlc(self):
        empty = draft(FE14, FE14Options("conquest", 0, require_chapter_coverage=False))
        self.assertEqual(0, empty.team_size)
        self.assertFalse(empty.coverage_feasible)
        with self.assertRaises(ValueError):
            draft(FE14, FE14Options("birthright", 2, required_characters=("anna",)))
        result = draft(FE14, FE14Options("birthright", 2, required_characters=("anna",),
                                         include_dlc_anna=True, seed=42))
        self.assertIn("dlc-anna", {chapter.number for chapter in result.required_chapters})
        self.assertTrue(result.coverage_feasible)
        with self.assertRaises(ValueError):
            validate_fates_relationships(replace(result, game_id="fe13"))


if __name__ == "__main__":
    unittest.main()
