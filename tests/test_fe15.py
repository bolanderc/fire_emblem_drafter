import itertools
import unittest
from dataclasses import replace

from fire_emblem_drafter import BaseDraftOptions, DraftOptions, FE15, FE15Options, draft
from fire_emblem_drafter.games.fe15.classes import FEMALE_BRANCHES, MALE_BRANCHES, OVERCLASSES, PROMOTIONS, _paths
from fire_emblem_drafter.games.fe15.data import FEMALE, LORDS


def roster(result):
    return {character.id for character in result.characters}


class ValentiaTests(unittest.TestCase):
    def test_catalog_and_default_coverage(self):
        self.assertEqual(34, len(FE15.characters))
        self.assertEqual(112, len(FE15.supports))
        self.assertEqual(10, len(OVERCLASSES))
        self.assertEqual(draft(FE15, BaseDraftOptions("story", 12, seed=42)),
                         draft(FE15, DraftOptions("story", 12, seed=42)))
        result = draft(FE15, FE15Options("story", 2, seed=42))
        self.assertEqual(2, len(roster(result)))
        self.assertEqual({"alm", "celica"}, {a.army for a in result.valentia.army_assignments})
        self.assertTrue(result.coverage_feasible)
        self.assertTrue(all(item.covered for item in result.chapter_coverage if item.coverage_required))
        coverage = {item.chapter.id: item for item in result.chapter_coverage}
        self.assertFalse(coverage["0:tutorial"].coverage_required)
        self.assertFalse(coverage["2:pirate-throne"].coverage_required)
        self.assertEqual(("alm",), coverage["5:vault-1"].scripted_free_character_ids)
        self.assertEqual(("celica",), coverage["2:novis-cemetery"].usable_character_ids)
        self.assertEqual(("conrad",), coverage["2:zofia-castle"].chapter.free_guest_character_ids)

    def test_army_quota_and_free_lord_policies(self):
        for values in ({"alm_team_size": 3}, {"celica_team_size": 5},
                       {"alm_team_size": 3, "celica_team_size": 5}):
            result = draft(FE15, FE15Options("story", 8, require_lords=True,
                                            lords_count_toward_size=False, seed=4, **values))
            armies = {item.character_id: item.army for item in result.valentia.army_assignments}
            self.assertEqual(3, sum(armies[entry.id] == "alm" for entry in result.drafted))
            self.assertEqual(5, sum(armies[entry.id] == "celica" for entry in result.drafted))
            self.assertEqual(LORDS, {entry.id for entry in result.free})
        result = draft(FE15, FE15Options("story", 0, require_lords=True, lords_count_toward_size=False,
                                        alm_team_size=0, seed=2))
        self.assertEqual(LORDS, roster(result))

    def test_flexible_villager_and_desert_routes(self):
        result = draft(FE15, FE15Options("story", 8, required_characters=("faye", "kliff", "sonya", "zeke"),
                                        route_choices={"faye-army": "faye-celica", "kliff-army": "kliff-alm"}, seed=5))
        armies = {item.character_id: item.army for item in result.valentia.army_assignments}
        self.assertEqual("celica", armies["faye"])
        self.assertEqual("alm", armies["kliff"])
        self.assertNotIn("deen", roster(result))
        self.assertEqual("recruit-sonya", result.routes[0].compatible_choices[0].id)
        self.assertTrue({"3:northern-desert", "3:grieth", "4:nuibaba"} <= {c.id for c in result.required_chapters})
        availability = {item.chapter.id: item.chapter.available_character_ids for item in result.chapter_coverage}
        self.assertNotIn("faye", availability["1:ram-woods"])
        self.assertNotIn("faye", availability["2:zofia-castle"])
        self.assertIn("faye", availability["3:zofian-coast"])
        self.assertNotIn("zeke", availability["4:rigel-plains"])
        self.assertIn("zeke", availability["4:rigel-falls"])
        self.assertEqual("2:zofia-castle", next(c for c in result.characters if c.id == "faye").recruitment_chapter_ids[0])
        with self.assertRaises(ValueError):
            draft(FE15, FE15Options("story", 8, required_characters=("sonya", "deen")))

    def test_coverage_disabled_and_invalid_options(self):
        defaults = FE15Options("story", 4, seed=1)
        for options in (
            replace(defaults, alm_team_size=3, celica_team_size=2), replace(defaults, alm_team_size=-1),
            replace(defaults, pitchfork_count=4), replace(defaults, pitchfork_count=None),
            replace(defaults, thabes_size=3), replace(defaults, include_postlude=True, thabes_size=11),
            replace(defaults, include_postlude=True, thabes_size=5), replace(defaults, alm_team_size=True),
            replace(defaults, campaign="act6", celica_team_size=1),
            replace(defaults, campaign="act6", include_postlude=True),
            replace(defaults, route_choices={"unknown": "alm"}),
            replace(defaults, route_choices={"desert": "invalid"}),
            replace(defaults, required_characters=("alm",), excluded_characters=("alm",)),
            replace(defaults, require_lords=True, excluded_characters=("alm",)),
            replace(defaults, alm_team_size=0), replace(defaults, alm_team_size=4),
        ):
            with self.subTest(options=options), self.assertRaises(ValueError):
                draft(FE15, options)
        result = draft(FE15, FE15Options("story", 1, required_characters=("mycen",),
                                        require_chapter_coverage=False, alm_team_size=1, seed=1))
        self.assertEqual({"mycen"}, roster(result))
        self.assertFalse(result.coverage_feasible)

    def test_thabes_subset_and_standalone(self):
        for campaign, postlude in (("story", True), ("act6", False)):
            result = draft(FE15, FE15Options(campaign, 12, include_postlude=postlude, thabes_size=10, seed=9))
            subset = set(result.valentia.thabes_character_ids)
            self.assertEqual(10, len(subset))
            self.assertTrue(subset <= roster(result) and subset & LORDS)
            self.assertEqual(subset, set(next(row.usable_character_ids for row in result.chapter_coverage if row.chapter.id == "6:thabes")))
            self.assertTrue(result.include_postlude and result.coverage_feasible)
            if campaign == "act6":
                self.assertEqual(4, len(result.chapter_coverage))
        options = FE15Options("story", 4, alm_team_size=0, celica_team_size=4, require_chapter_coverage=False,
                              include_postlude=True, thabes_size=1, seed=1)
        self.assertEqual(("celica",), draft(FE15, options).valentia.thabes_character_ids)
        with self.assertRaises(ValueError):
            draft(FE15, FE15Options("act6", 4, excluded_characters=("alm", "celica")))
        result = draft(FE15, FE15Options("act6", 4, excluded_characters=("alm", "celica"),
                                        require_chapter_coverage=False, seed=1))
        self.assertFalse(result.coverage_feasible)

    def test_directional_supports_and_dlc(self):
        options = FE15Options("story", 8, required_characters=("alm", "faye", "lukas", "forsyth", "clair", "mathilda"),
                              route_choices={"faye-army": "faye-celica"}, seed=4)
        base = draft(FE15, options)
        pairs = {support.character_ids: support for support in base.supports}
        faye = pairs[("faye", "alm")]
        self.assertEqual(-15, faye.bonus("A").avoid)
        self.assertEqual(3, faye.bonus("none").critical)
        self.assertEqual((20, 45, 90), faye.point_requirements)
        self.assertEqual((1, 3, 4), faye.unlock_acts)
        self.assertEqual("C", faye.maximum_rank)
        self.assertEqual("", pairs[("lukas", "forsyth")].maximum_rank)
        with self.assertRaises(ValueError):
            pairs[("lukas", "forsyth")].bonus("A")
        extra = draft(FE15, replace(options, include_dlc_supports=True, include_postlude=True))
        pairs = {support.character_ids: support for support in extra.supports}
        self.assertEqual("A", pairs[("faye", "alm")].maximum_rank)
        self.assertEqual("A", pairs[("lukas", "forsyth")].maximum_rank)
        self.assertIn("dlc:outpost-rescue", {chapter.id for chapter in extra.required_chapters})
        self.assertIn("dlc:flight-from-ruins", {chapter.id for chapter in extra.required_chapters})

    def test_class_paths_and_spell_levels(self):
        options = FE15Options("story", 10, required_characters=("faye", "silque", "saber", "delthea", "tatiana"), seed=13)
        result = draft(FE15, options)
        paths = {path.character_id: path for path in result.valentia.class_paths}
        self.assertEqual(FEMALE_BRANCHES, paths["faye"].branch_choices)
        self.assertEqual({("saint", "Anew", 14), ("priestess", "Freeze", 6)},
                         {(spell.class_id, spell.name, spell.learn_level) for spell in paths["faye"].spells
                          if spell.name in ("Anew", "Freeze")})
        expel = next(spell for spell in paths["silque"].spells if spell.name == "Expel")
        self.assertEqual(("saint", 3), (expel.early_promotion_class_id, expel.early_promotion_level))
        self.assertEqual(4, paths["alm"].steps[-1].unlock_act)
        self.assertEqual(0, result.valentia.pitchforks_used)
        for seed in range(10):
            result = draft(FE15, replace(options, randomize_classes=True, pitchfork_count=3,
                                         allow_dread_fighter_loop=True, include_overclasses=True, seed=seed))
            count = 0
            for path in result.valentia.class_paths:
                for previous, current in zip(path.steps, path.steps[1:]):
                    if current.method == "pitchfork":
                        count += 1
                        self.assertNotIn(path.character_id, LORDS)
                    elif current.method == "dread-fighter-loop":
                        self.assertEqual("dread-fighter", previous.class_id)
                        self.assertEqual(10, current.minimum_level)
                    elif previous.class_id.startswith("villager"):
                        self.assertIn(current.class_id, FEMALE_BRANCHES if path.character_id in FEMALE else MALE_BRANCHES)
                    else:
                        self.assertEqual((current.class_id, current.minimum_level), PROMOTIONS[previous.class_id])
            self.assertEqual(count, result.valentia.pitchforks_used)
            self.assertLessEqual(count, 3)
        all_paths = _paths("saber", replace(options, randomize_classes=True, allow_dread_fighter_loop=True))
        self.assertTrue(any(any(step.method == "dread-fighter-loop" for step in path) for path, _ in all_paths))

    def test_small_pool_quota_oracle(self):
        pool = {"alm", "gray", "faye", "celica", "saber", "mae"}
        excluded = tuple(sorted({character.id for character in FE15.characters} - pool))
        for size, alm_size in itertools.product(range(5), range(5)):
            if alm_size > size:
                continue
            options = FE15Options("story", size, alm_team_size=alm_size, excluded_characters=excluded,
                                  route_choices={"faye-army": "faye-alm"}, seed=42)
            legal = any("alm" in team and team & {"celica"} and len(team & {"alm", "gray", "faye"}) == alm_size
                        for team in map(set, itertools.combinations(sorted(pool), size)))
            if legal:
                self.assertTrue(draft(FE15, options).coverage_feasible)
            else:
                with self.assertRaises(ValueError):
                    draft(FE15, options)
