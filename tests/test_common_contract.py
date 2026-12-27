import unittest
from dataclasses import replace

from fire_emblem_drafter import (BaseDraftOptions, FE7, FE8, FE9, FE10, FE11, FE13, FE14, FE15,
                                 FE16, FE17, FE18, FE7Options, FE8Options, FE9Options, FE10Options,
                                 FE11Options, FE13Options, FE14Options, FE15Options, FE16Options,
                                 FE17Options, FE18Options, draft)
from fire_emblem_drafter.drafting.contract import RETAINERS, SCRIPTED_FREE, automatic_ids, family_supports_feasible
from fire_emblem_drafter.drafting.result import DraftResult
from fire_emblem_drafter.models.support import AwakeningSupport
from fire_emblem_drafter.models import Chapter, Character, Game


CASES = (
    (FE7, FE7Options("hector", 12, seed=42)),
    (FE8, FE8Options("eirika", 12, seed=42)),
    (FE9, FE9Options("story", 12, seed=42)),
    (FE10, FE10Options("story", 15, seed=42)),
    (FE11, FE11Options("normal", 12, seed=42)),
    (FE13, FE13Options("story", 12, seed=42)),
    (FE14, FE14Options("birthright", 12, seed=42)),
    (FE15, FE15Options("story", 12, seed=42)),
    (FE16, FE16Options("azure-moon", 12, seed=42)),
    (FE17, FE17Options("story", 12, seed=42)),
    (FE18, FE18Options("cai", 8, seed=42)),
)


class CommonDraftContractTests(unittest.TestCase):
    def test_common_options_and_retainers(self):
        for game, options in CASES:
            with self.subTest(game=game.id):
                result = draft(game, replace(options, require_retainers=True))
                self.assertTrue(result.coverage_feasible)
                self.assertEqual(result.team_size, options.team_size)
                selected = {entry.id for entry in result.drafted}
                expected = set(RETAINERS[game.id][options.campaign])
                if game == FE11:
                    casualties = result.prologue_casualties
                    expected -= {casualties.decoy_character_id, *casualties.additional_loss_character_ids}
                self.assertEqual(set(result.retainer_ids), expected)
                self.assertTrue(expected <= selected)
                self.assertFalse(set(result.retainer_ids) & {entry.id for entry in result.free})
                self.assertEqual(result, draft(game, replace(options, require_retainers=True)))
                ordinary = draft(game, options)
                self.assertEqual(ordinary.retainer_ids, ())
                self.assertTrue(all(row.covered for row in ordinary.chapter_coverage if row.coverage_required))

    def test_scripted_maps_do_not_force_lords(self):
        for game, options, lord, map_id in (
            (FE9, FE9Options("story", 10, seed=42), "ike", "story:p"),
            (FE10, FE10Options("story", 15, seed=42), "micaiah", "story:1-9"),
            (FE11, FE11Options("normal", 12, seed=42), "marth", "normal:p1"),
            (FE13, FE13Options("story", 6, seed=42), "chrom", "story:premonition"),
            (FE14, FE14Options("birthright", 10, seed=42), "corrin", "birthright:0"),
            (FE15, FE15Options("story", 8, seed=42), "alm", "5:vault-1"),
            (FE17, FE17Options("story", 6, seed=42), "alear", "story:0"),
        ):
            with self.subTest(game=game.id):
                result = draft(game, replace(options, excluded_characters=(lord,)))
                self.assertNotIn(lord, {c.id for c in result.characters})
                row = next(row for row in result.chapter_coverage if row.chapter.id == map_id)
                self.assertTrue(row.covered)
                self.assertFalse(row.coverage_required)
                self.assertEqual(row.coverage_reason, "exempt")
                self.assertIn(lord, row.scripted_free_character_ids)
                self.assertTrue(result.coverage_feasible)
        for game, _ in CASES:
            self.assertTrue(set(SCRIPTED_FREE.get(game.id, {})) <= {chapter.id for chapter in game.chapters})

    def test_manual_free_lord_policy(self):
        for game, options, lord in ((FE9, FE9Options("story", 5, seed=42), "ike"),
                                     (FE14, FE14Options("birthright", 5, seed=42), "corrin"),
                                     (FE18, FE18Options("cai", 5, seed=42), "cai")):
            with self.subTest(game=game.id):
                result = draft(game, replace(options, required_characters=(lord,), lords_count_toward_size=False))
                self.assertIn(lord, {entry.id for entry in result.free})
                self.assertEqual(result.team_size, options.team_size)

    def test_random_campaign_and_support_rules(self):
        for game, options in CASES:
            with self.subTest(game=game.id):
                result = draft(game, replace(options, campaign="random", campaign_pool=(options.campaign,)))
                self.assertEqual(result.campaign, options.campaign)
                result = draft(game, replace(options, require_recruit_supports=True))
                partners = dict(result.eligible_support_partners)
                for character in result.characters:
                    if character.id not in automatic_ids(result) and not character.is_lord and not character.free:
                        self.assertTrue(partners[character.id], character.id)
        result = draft(FE18, FE18Options("random", 5, campaign_pool=("salvation",), seed=42))
        self.assertEqual(result.campaign, "salvation")
        with self.assertRaises(ValueError):
            draft(FE7, FE7Options("lyn", 2, required_characters=("dorcas",), require_recruit_supports=True, seed=42))
        self.assertTrue(draft(FE7, FE7Options("lyn", 2, require_retainers=True, require_recruit_supports=True, seed=42)).coverage_feasible)

    def test_coverage_scopes_distinguish_optional_and_required_maps(self):
        game = Game("sample", "Sample", ("story",),
                    (Character("a", "A", "", ("start",)), Character("b", "B", "", ("extra",))),
                    (Chapter("start", "1", "Start", "story", available_character_ids=("a",)),
                     Chapter("extra", "2", "Optional", "story", optional=True, available_character_ids=("b",))), ())
        default = BaseDraftOptions("story", 1, required_characters=("a",), seed=42)
        result = draft(game, default)
        row = next(r for r in result.chapter_coverage if r.chapter.id == "extra")
        self.assertFalse(row.coverage_required)
        self.assertFalse(row.covered)
        self.assertTrue(result.coverage_feasible)
        with self.assertRaises(ValueError):
            draft(game, replace(default, coverage_scope="reachable"))
        result = draft(game, replace(default, coverage_scope="reachable", require_chapter_coverage=False))
        self.assertFalse(result.coverage_feasible)
        result = draft(game, replace(default, team_size=2, required_characters=("a", "b")))
        self.assertTrue(next(r for r in result.chapter_coverage if r.chapter.id == "extra").coverage_required)
        self.assertTrue(result.coverage_feasible)
        result = draft(game, replace(default, team_size=2, required_characters=("a", "b"), coverage_scope="story"))
        self.assertFalse(next(r for r in result.chapter_coverage if r.chapter.id == "extra").coverage_required)

    def test_family_supports_require_one_compatible_marriage_set(self):
        def family(first, second, parents):
            return AwakeningSupport((first, second), ("", ""), (),
                                   family_conditions=((parents,),), ordinary_support=False)
        def distinct(pairs):
            people = [unit for pair in pairs for unit in pair]
            return len(people) == len(set(people))
        result = DraftResult("fe13", "story", False, (), (),
                             (family("child-a", "p", ("p", "q")), family("child-b", "p", ("p", "r"))), (),
                             eligible_support_partners=(("child-a", ("p",)), ("child-b", ("p",)),
                                                        ("p", ("child-a", "child-b"))),
                             required_support_character_ids=("child-a", "child-b"))
        self.assertFalse(family_supports_feasible(result, (), False, distinct))
        self.assertFalse(family_supports_feasible(result, (("p", "q"),), True, distinct))
        ordinary = AwakeningSupport(("child-b", "p"), ("", ""), ())
        valid = replace(result, supports=(result.supports[0], ordinary))
        self.assertTrue(family_supports_feasible(valid, (), False, distinct))
        self.assertTrue(family_supports_feasible(valid, (("p", "q"),), True, distinct))
        self.assertFalse(family_supports_feasible(valid, (("p", "r"),), True, distinct))

    def test_typed_positional_and_unsupported_options(self):
        self.assertTrue(FE8Options("eirika", 8, False, True, (), (), {}, 42, True, True).include_postlude)
        with self.assertRaises(ValueError):
            draft(FE7, FE7Options("hector", 6, randomize_classes=True))
        with self.assertRaises(ValueError):
            draft(FE10, FE10Options("story", 6, coverage_scope="invalid"))
        with self.assertRaises(ValueError):
            draft(FE17, FE17Options("story", 6, campaign_pool=("story",)))
