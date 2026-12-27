import unittest
from dataclasses import fields, replace

from fire_emblem_drafter import (
    BaseDraftOptions, DraftOptions, FE7, FE7Options, FE8, FE8Options,
    FE9, FE9Options, FE10, FE10Options, FE11, FE11Options, FE13, FE13Options, FE14, FE14Options, FE15, FE15Options, FE16, FE16Options, FE17, FE17Options, FE18, FE18Options, draft,
)
from fire_emblem_drafter.models import Game
from tests.test_snapshots import CASES


GAME_OPTIONS = {
    FE7.id: FE7Options, FE8.id: FE8Options, FE9.id: FE9Options,
    FE10.id: FE10Options, FE11.id: FE11Options, FE13.id: FE13Options, FE14.id: FE14Options, FE15.id: FE15Options, FE16.id: FE16Options, FE17.id: FE17Options, FE18.id: FE18Options,
}


class GameOptionsTests(unittest.TestCase):
    def test_game_specific_fields(self):
        common = {item.name for item in fields(BaseDraftOptions)}
        self.assertEqual(common, {
            "campaign", "team_size", "require_lords", "lords_count_toward_size",
            "required_characters", "excluded_characters", "route_choices", "seed",
            "require_chapter_coverage", "campaign_pool", "require_retainers", "require_recruit_supports",
            "coverage_scope", "randomize_classes",
        })
        expected = {
            FE7Options: {"include_lyn"},
            FE8Options: {"include_postlude", "randomize_classes", "both_routes_cleared"},
            FE9Options: {"include_postlude", "completed_story_clears", "difficulty", "linked_gba_games",
                         "randomize_classes"},
            FE10Options: {"lord_scope", "include_tower", "tower_size", "new_game_plus", "transferred_a_supports"},
            FE11Options: {"randomize_classes", "include_gaidens"},
            FE13Options: {"include_children", "avatar_gender", "parent_draft_policy", "required_marriages",
                          "randomize_classes", "include_spotpass_paralogues", "include_dlc_classes"},
            FE14Options: {"include_children", "avatar_gender", "avatar_talent", "lord_scope",
                          "parent_draft_policy", "required_marriages", "required_friendships",
                          "randomize_classes", "include_partner_seals", "include_friendship_seals",
                          "owned_campaign_count", "include_dlc_classes", "include_dlc_anna",
                          "avatar_boon", "avatar_bane"},
            FE18Options: {"campaign_pool", "require_auto_recruits", "require_recruit_supports", "randomize_classes",
                          "include_limited_classes", "fresh_start", "avatar_gender", "starting_gold", "starting_inventory",
                          "starting_support_points", "starting_renown_points", "completed_quests", "completed_routes",
                          "prior_recruits", "prior_drafts", "item_purchase_discount", "dining_discount", "anna_shop_cleared"},
            FE17Options: {"randomize_emblems", "randomize_classes", "include_dlc_emblems", "include_xenologue_recruits",
                          "include_xenologue_classes", "xenologue_cleared_after_chapter"},
            FE16Options: {"campaign_pool", "avatar_gender", "randomize_classes", "randomize_dancer",
                          "dancer_character_id", "include_ashen_wolves", "include_dlc_anna", "include_dlc_classes",
                          "cindered_shadows_cleared_chapters"},
            FE15Options: {"alm_team_size", "celica_team_size", "include_postlude", "thabes_size", "randomize_classes",
                          "pitchfork_count", "allow_dread_fighter_loop", "include_overclasses", "include_dlc_supports"},
        }
        for option_type, extra_fields in expected.items():
            with self.subTest(option_type=option_type.__name__):
                self.assertTrue(issubclass(option_type, BaseDraftOptions))
                self.assertEqual({item.name for item in fields(option_type)}, common | extra_fields)
        with self.assertRaises(TypeError):
            FE8Options("eirika", 12, tower_size=10)
        with self.assertRaises(TypeError):
            FE11Options("hard", 12, both_routes_cleared=True)

    def test_every_snapshot_matches_legacy_and_typed_options(self):
        for name, game, legacy in CASES:
            if not isinstance(legacy, DraftOptions):
                continue
            with self.subTest(case=name):
                option_type = GAME_OPTIONS[game.id]
                typed = option_type(**{item.name: getattr(legacy, item.name) for item in fields(option_type)})
                self.assertEqual(draft(game, legacy), draft(game, typed))

    def test_base_options_use_game_defaults(self):
        for game, campaign in ((FE7, "hector"), (FE8, "eirika"), (FE9, "story"),
                               (FE10, "story"), (FE11, "hard"), (FE13, "story"), (FE14, "birthright"), (FE15, "story"), (FE16, "azure-moon"), (FE17, "story")):
            with self.subTest(game=game.id):
                common = BaseDraftOptions(campaign, 12, seed=42)
                default = GAME_OPTIONS[game.id](campaign, 12, seed=42)
                self.assertEqual(draft(game, common), draft(game, default))
        self.assertEqual(draft(FE13, DraftOptions("story", 12, seed=42)),
                         draft(FE13, FE13Options("story", 12, seed=42)))

    def test_wrong_game_type_rejected_even_with_shared_campaign(self):
        for game, option_type in ((FE9, FE10Options), (FE10, FE9Options)):
            with self.subTest(game=game.id), self.assertRaisesRegex(ValueError, "cannot be used with"):
                draft(game, option_type("story", 12))
        custom = Game("sample", "Sample", ("story",), (), (), ())
        with self.assertRaisesRegex(ValueError, "cannot be used with"):
            draft(custom, FE9Options("story", 0))
        self.assertEqual(draft(custom, BaseDraftOptions("story", 0)).team_size, 0)

    def test_typed_validation_and_replacement(self):
        self.assertEqual(replace(FE8Options("eirika", 12), seed=42), FE8Options("eirika", 12, seed=42))
        for game, options, message in (
            (FE7, FE7Options("lyn", 12, include_lyn=True), "A prelude requires"),
            (FE8, FE8Options("invalid", 12), "Unknown campaign"),
            (FE8, FE8Options("eirika", -1), "Team size"),
            (FE9, FE9Options("trial-maps", 12, completed_story_clears=0), "Trial Maps require"),
            (FE10, FE10Options("story", 12, tower_size=18), "Tower size"),
            (FE11, FE11Options("hard", 12, route_choices={"finale": "nagi"}), "Unavailable route choice"),
        ):
            with self.subTest(game=game.id, options=options), self.assertRaisesRegex(ValueError, message):
                draft(game, options)

    def test_legacy_positional_arguments_unchanged(self):
        legacy = DraftOptions("hector", 12, True, True, False, ("ninian",), (), {}, 42)
        self.assertTrue(legacy.include_lyn and legacy.require_lords)
        self.assertFalse(legacy.lords_count_toward_size)
        equivalent = FE7Options("hector", 12, include_lyn=True, require_lords=True,
                                lords_count_toward_size=False, required_characters=("ninian",), seed=42)
        self.assertEqual(draft(FE7, legacy), draft(FE7, equivalent))
