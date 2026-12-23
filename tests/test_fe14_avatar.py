import itertools
import unittest
from dataclasses import replace

from fire_emblem_drafter import FE14, FE14Options, draft
from fire_emblem_drafter.games.fe14.avatar import STATS, avatar_increments, select_traits


class AvatarTraitTests(unittest.TestCase):
    def test_all_legal_profiles(self):
        for boon, bane in itertools.permutations(STATS, 2):
            with self.subTest(boon=boon, bane=bane):
                self.assertEqual((boon, bane), select_traits(boon, bane, 42))
                attack, guard = avatar_increments(boon, bane)
                self.assertEqual((10, 0, 0, 0), attack[0])
                self.assertEqual(5, len(attack))
                self.assertEqual((1, 1, 1, 2), tuple(sum(row) for row in guard))
                self.assertTrue(all(len(row) == 8 and row[-1] == 0 for row in guard))
                self.assertTrue(all(len(row) == 4 and min(row) >= 0 for row in attack))

    def test_attack_stance_bane_groups(self):
        hit = (5, 0, 0, 0)
        avoid = (0, 5, 0, 0)
        critical = (0, 0, 3, 0)
        dodge = (0, 0, 0, 5)
        base = (10, 0, 0, 0)
        for boon, bane, expected in (
            ("strength", "hp", (base, avoid, critical, dodge, (0, 0, 6, 0))),
            ("luck", "magic", (base, avoid, dodge, dodge, (5, 0, 0, 5))),
            ("skill", "speed", (base, hit, critical, dodge, (5, 0, 3, 0))),
            ("speed", "resistance", (base, avoid, critical, avoid, (5, 0, 3, 0))),
        ):
            self.assertEqual(expected, avatar_increments(boon, bane)[0])

    def test_guard_stance_reference_profiles(self):
        # Numeric source examples, in Str/Mag/Skl/Spd/Lck/Def/Res/Mov order.
        for boon, bane, expected in (
            ("hp", "luck", ((0, 0, 0, 0, 0, 0, 1, 0), (0, 0, 0, 0, 0, 1, 0, 0),
                            (0, 0, 0, 1, 0, 0, 0, 0), (0, 0, 0, 0, 0, 1, 1, 0))),
            ("strength", "resistance", ((1, 0, 0, 0, 0, 0, 0, 0), (0, 0, 0, 0, 0, 1, 0, 0),
                                        (0, 0, 0, 0, 0, 1, 0, 0), (2, 0, 0, 0, 0, 0, 0, 0))),
            ("magic", "luck", ((0, 0, 0, 1, 0, 0, 0, 0), (0, 0, 0, 0, 0, 1, 0, 0),
                               (0, 0, 0, 1, 0, 0, 0, 0), (0, 1, 0, 0, 0, 0, 1, 0))),
            ("resistance", "strength", ((0, 0, 0, 0, 0, 0, 1, 0), (0, 0, 0, 1, 0, 0, 0, 0),
                                         (0, 0, 0, 1, 0, 0, 0, 0), (0, 0, 0, 0, 0, 0, 2, 0))),
        ):
            self.assertEqual(expected, avatar_increments(boon, bane)[1])

    def test_selection_and_validation(self):
        self.assertEqual(("magic", "luck"), select_traits("Clever", "Unlucky", 42))
        self.assertEqual(("strength", "defense"), select_traits("str", "def", 42))
        profiles = set()
        for seed in range(20):
            random_pair = select_traits("random", "random", seed)
            self.assertEqual(random_pair, select_traits("random", "random", seed))
            self.assertNotEqual(*random_pair)
            profiles.add(random_pair)
            self.assertEqual("speed", select_traits("speed", "random", seed)[0])
            self.assertNotEqual("speed", select_traits("speed", "random", seed)[1])
            self.assertEqual("hp", select_traits("random", "hp", seed)[1])
            self.assertNotEqual("hp", select_traits("random", "hp", seed)[0])
        self.assertGreater(len(profiles), 1)
        options = FE14Options("birthright", 3, seed=42)
        for changes in ({"avatar_boon": "weak"}, {"avatar_bane": "robust"},
                        {"avatar_boon": "magic", "avatar_bane": "dull"}, {"avatar_boon": None}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                draft(FE14, replace(options, **changes))

    def test_draft_applies_profile_and_preserves_other_choices(self):
        options = FE14Options("birthright", 4, avatar_gender="male",
                              required_characters=("corrin", "azura", "kana", "shigure"),
                              required_marriages=(("corrin", "azura"),), randomize_classes=True, seed=42)
        randomized = draft(FE14, options)
        self.assertEqual(select_traits("random", "random", 42),
                         (randomized.fates.avatar_boon, randomized.fates.avatar_bane))
        self.assertEqual(randomized, draft(FE14, replace(options, avatar_boon=randomized.fates.avatar_boon,
                                                         avatar_bane=randomized.fates.avatar_bane)))
        first = draft(FE14, replace(options, avatar_boon="strength", avatar_bane="hp"))
        second = draft(FE14, replace(options, avatar_boon="magic", avatar_bane="luck"))
        self.assertEqual(randomized.characters, first.characters)
        self.assertEqual(first.class_assignments, second.class_assignments)
        self.assertEqual(first.fates.avatar_talent, second.fates.avatar_talent)
        self.assertEqual(first.fates.parent_choices, second.fates.parent_choices)
        self.assertEqual(first.chapter_coverage, second.chapter_coverage)
        self.assertEqual(first, draft(FE14, replace(options, avatar_boon="strength", avatar_bane="hp")))
        supports = {support.character_ids: support for support in first.supports}
        other_supports = {support.character_ids: support for support in second.supports}
        corrin = supports["azura", "corrin"]
        self.assertEqual(9, corrin.bonus("S").critical)
        self.assertEqual((3, 0, 1, 1, 0, 0, 0, 0), corrin.bonus_choices[0].guard_bonuses[3])
        self.assertNotEqual(corrin.bonus("S"), other_supports["azura", "corrin"].bonus("S"))
        self.assertEqual(supports["corrin", "azura"], other_supports["corrin", "azura"])
        # Father contributes Guard C/A and Attack B/S to each child.
        for child in ("kana", "shigure"):
            choice = supports["azura", child].bonus_choices[0]
            other = other_supports["azura", child].bonus_choices[0]
            self.assertEqual((1, 0, 0, 0, 0, 0, 0, 0), choice.guard_bonuses[0])
            self.assertEqual((0, 0, 0, 1, 0, 0, 0, 0), other.guard_bonuses[0])
            self.assertNotEqual(choice.attack_bonuses[3], other.attack_bonuses[3])

    def test_maternal_inheritance(self):
        options = FE14Options("birthright", 4, avatar_gender="female",
                              required_characters=("corrin", "silas", "kana", "sophie"),
                              required_marriages=(("corrin", "silas"),), seed=42)
        first = draft(FE14, replace(options, avatar_boon="skill", avatar_bane="speed"))
        second = draft(FE14, replace(options, avatar_boon="hp", avatar_bane="luck"))
        for child in ("kana", "sophie"):
            first_support = next(s for s in first.supports if s.character_ids == ("silas", child))
            second_support = next(s for s in second.supports if s.character_ids == ("silas", child))
            first_bonus, second_bonus = first_support.bonus_choices[0], second_support.bonus_choices[0]
            self.assertEqual(first_bonus.guard_bonuses[0], second_bonus.guard_bonuses[0])
            self.assertNotEqual(first_bonus.guard_bonuses[3], second_bonus.guard_bonuses[3])
            self.assertEqual(15, first_support.bonus("C").hit)
            self.assertEqual(10, second_support.bonus("C").hit)


if __name__ == "__main__":
    unittest.main()
