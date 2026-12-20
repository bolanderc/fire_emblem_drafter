import unittest
from dataclasses import replace

from fire_emblem_drafter import FE7, FE8, FE9, FE11, DraftOptions, draft


def assignments(game, options):
    return {assignment.character_id: assignment for assignment in draft(game, options).class_assignments}


class PromotionTests(unittest.TestCase):
    def test_fe8_all_recruits_and_default_mode(self):
        options = DraftOptions("eirika", 43, include_postlude=True, seed=42)
        normal = assignments(FE8, options)
        randomized = assignments(FE8, replace(options, randomize_classes=True))
        self.assertEqual(set(normal), {character.id for character in FE8.characters})
        self.assertEqual(set(normal), set(randomized))
        self.assertEqual(normal["eirika"].promotion_class_id, "great-lord")
        self.assertEqual(normal["franz"].promotion_class_id, "")
        self.assertEqual(normal["ross"].promotion_class_id, "")
        for unit in ("seth", "tethys", "myrrh", "lyon", "orson"):
            self.assertEqual(normal[unit], randomized[unit])
            self.assertFalse(normal[unit].promotion_class_id)
        catalog = {unit_class.id: unit_class for unit_class in FE8.classes}
        for assignment in randomized.values():
            self.assertEqual(assignment.assigned_class_id, assignment.canon_class_id)
            previous = assignment.canon_class_id
            for step in (*assignment.intermediate_class_ids, assignment.promotion_class_id):
                if step:
                    self.assertIn(step, catalog[previous].promotion_choices)
                    previous = step
            self.assertFalse(catalog[previous].promotion_choices)
            self.assertFalse(assignment.promotion_weapon_type)

    def test_fe8_trainee_paths_and_unlock(self):
        required = ("ross", "amelia", "ewan")
        options = DraftOptions("ephraim", 3, required_characters=required,
                               require_chapter_coverage=False, randomize_classes=True)
        expected = {
            "ross": {("fighter", "hero"), ("fighter", "warrior"),
                     ("pirate", "warrior"), ("pirate", "berserker")},
            "amelia": {("cavalier", "paladin"), ("cavalier", "great-knight"),
                       ("knight", "general"), ("knight", "great-knight")},
            "ewan": {("mage", "sage"), ("mage", "mage-knight"),
                     ("shaman", "druid"), ("shaman", "summoner")},
        }
        extra = {
            "ross": {("journeyman-2", "hero"), ("journeyman-2", "journeyman-3")},
            "amelia": {("recruit-2", "paladin"), ("recruit-2", "recruit-3")},
            "ewan": {("pupil-2", "sage"), ("pupil-2", "pupil-3")},
        }
        for unlocked in (False, True):
            observed = {unit: set() for unit in required}
            for seed in range(100):
                result = assignments(FE8, replace(options, both_routes_cleared=unlocked, seed=seed))
                for unit, assignment in result.items():
                    self.assertEqual(len(assignment.intermediate_class_ids), 1)
                    observed[unit].add((*assignment.intermediate_class_ids, assignment.promotion_class_id))
            self.assertEqual(observed, {
                unit: paths | (extra[unit] if unlocked else set()) for unit, paths in expected.items()
            })

    def test_fe9_fixed_classes_and_weapon_choices(self):
        choices = {
            "oscar": {"sword", "axe", "bow"}, "kieran": {"sword", "lance", "bow"},
            "astrid": {"sword", "lance", "axe"}, "makalov": {"lance", "axe", "bow"},
            "soren": {"staff", "knife"}, "ilyana": {"staff", "knife"}, "tormod": {"staff", "knife"},
        }
        fixed = {"ike": "lord", "volke": "assassin", "sothe": "", "boyd": "warrior",
                 "mist": "valkyrie", "titania": "", "calill": "", "lethe": "", "tibarn": ""}
        options = DraftOptions("story", len(choices) + len(fixed), require_chapter_coverage=False,
                               required_characters=tuple(choices) + tuple(fixed), seed=42)
        normal = assignments(FE9, options)
        self.assertTrue(all(not a.promotion_weapon_type for a in normal.values()))
        actual = {unit: set() for unit in choices}
        for seed in range(50):
            selected = assignments(FE9, replace(options, randomize_classes=True, seed=seed))
            for unit in choices:
                self.assertEqual(selected[unit].promotion_class_id, normal[unit].promotion_class_id)
                self.assertEqual(selected[unit].promotion_class_id, "paladin" if unit in (
                    "oscar", "kieran", "astrid", "makalov") else "sage")
                actual[unit].add(selected[unit].promotion_weapon_type)
            for unit, promotion in fixed.items():
                self.assertEqual(selected[unit], normal[unit])
                self.assertEqual(selected[unit].promotion_class_id, promotion)
        self.assertEqual(actual, choices)

    def test_rosters_and_postludes_are_seed_stable(self):
        for game, campaign in ((FE8, "eirika"), (FE8, "ephraim"), (FE8, "creature-campaign"),
                               (FE9, "story"), (FE9, "trial-maps")):
            options = DraftOptions(campaign, 12, seed=42, include_postlude=True,
                                   require_lords=True, lords_count_toward_size=False)
            normal = draft(game, options)
            randomized = draft(game, replace(options, randomize_classes=True))
            self.assertEqual(normal, replace(randomized, class_assignments=normal.class_assignments))
            self.assertEqual(randomized, draft(game, replace(options, randomize_classes=True)))
            self.assertEqual({a.character_id for a in randomized.class_assignments},
                             {character.id for character in randomized.characters})

    def test_validation(self):
        for game, campaign in ((FE7, "hector"), (FE9, "story"), (FE11, "hard")):
            with self.assertRaisesRegex(ValueError, "Both-routes-cleared"):
                draft(game, DraftOptions(campaign, 12, both_routes_cleared=True))
        with self.assertRaisesRegex(ValueError, "Shadow Dragon options"):
            draft(FE8, DraftOptions("eirika", 12, include_gaidens=True))
        with self.assertRaisesRegex(ValueError, "Class randomization"):
            draft(FE7, DraftOptions("hector", 12, randomize_classes=True))
        branch = next(c for c in FE8.classes if c.id == "cavalier")
        for malformed, message in (
            (replace(branch, branching_promotion_class_ids=("missing",)), "Unknown promotion"),
            (replace(branch, promotion_class_id="paladin"), "Conflicting promotion"),
            (replace(branch, branching_promotion_class_ids=("cavalier",)), "advance tiers"),
        ):
            with self.assertRaisesRegex(ValueError, message):
                replace(FE8, classes=tuple(malformed if c == branch else c for c in FE8.classes))
        with self.assertRaisesRegex(ValueError, "Invalid class profile"):
            replace(FE9, class_profiles=(replace(FE9.class_profiles[0], promotion_override=("sage",)),)
                    + FE9.class_profiles[1:])
