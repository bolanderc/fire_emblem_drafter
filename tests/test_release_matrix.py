"""Release gate: public draft invariants across all supported campaigns."""

import json
import os
import unittest
from collections import Counter
from dataclasses import asdict, replace

from fire_emblem_drafter import FE7, FE7Options, FE11, FE11Options, FE14, FE14Options, draft
from fire_emblem_drafter.drafting.contract import RETAINERS, SCRIPTED_FREE
from fire_emblem_drafter.games.fe18.budget import DIVINE_ITEMS
from tests.test_common_contract import CASES


CAMPAIGNS = tuple((game, replace(options, campaign=campaign,
                                team_size=8 if campaign in ("lyn", "cindered-shadows") else options.team_size))
                  for game, options in CASES for campaign in game.campaigns)


def profiled_options(game, template, seed):
    """Seven pairwise boolean patterns plus three rotating coverage scopes."""
    bits = tuple(bool(seed & mask) for mask in (1, 2, 4))
    a, b, c = bits
    flags = (a, b, c, a ^ b, a ^ c, b ^ c, a ^ b ^ c)
    free = flags[1]
    size = template.team_size
    if template.campaign == "cindered-shadows" and flags[0] and free:
        size = 6
    return replace(template, seed=seed, team_size=size, require_lords=flags[0],
                   lords_count_toward_size=not free, require_retainers=flags[2],
                   require_recruit_supports=flags[3],
                   randomize_classes=flags[4] and game.id not in ("fe7", "fe10"),
                   require_chapter_coverage=not flags[5],
                   coverage_scope=("required", "story", "reachable")[(seed // 8) % 3])


def assert_invariants(test, game, options, result):
    by_id = {character.id: character for character in game.characters}
    selected = {character.id for character in result.characters}
    entries = result.drafted + result.free
    slots = {entry.id for entry in entries}
    test.assertEqual(result.game_id, game.id)
    test.assertIn(result.campaign, game.campaigns)
    if options.campaign != "random":
        test.assertEqual(result.campaign, options.campaign)
    elif options.campaign_pool:
        test.assertIn(result.campaign, options.campaign_pool)
    test.assertEqual(result.team_size, options.team_size)
    test.assertEqual(len(slots), len(entries))
    test.assertEqual(len(selected), len(result.characters))
    test.assertTrue(selected <= set(by_id))
    for entry in entries:
        test.assertTrue(entry.characters)
        test.assertTrue(all(character.slot_id == entry.id for character in entry.characters))
    for unit in options.required_characters:
        test.assertIn(by_id[unit].slot_id if unit in by_id else unit, slots)
    for unit in options.excluded_characters:
        test.assertNotIn(by_id[unit].slot_id if unit in by_id else unit, slots)
    if options.require_retainers:
        expected = set(RETAINERS[game.id][result.campaign])
        if game == FE7 and result.include_lyn:
            expected.update(RETAINERS["fe7"]["lyn"])
        if result.prologue_casualties:
            expected -= {result.prologue_casualties.decoy_character_id, *result.prologue_casualties.additional_loss_character_ids}
        test.assertEqual(set(result.retainer_ids), expected)
        test.assertTrue(expected <= {entry.id for entry in result.drafted})
    else:
        test.assertFalse(result.retainer_ids)
    test.assertIsInstance(result.coverage_feasible, bool)
    maps = {row.chapter.id: row for row in result.chapter_coverage}
    test.assertEqual(len(maps), len(result.chapter_coverage))
    # Every prerequisite must be represented in coverage, even when exempt.
    test.assertTrue({chapter.id for chapter in result.required_chapters} <= maps.keys())
    for row in result.chapter_coverage:
        test.assertTrue(set(row.usable_character_ids) <= selected)
        test.assertTrue(set(row.usable_character_ids) <= set(row.chapter.available_character_ids))
        test.assertFalse(set(row.usable_character_ids) & set(row.chapter.free_guest_character_ids))
        expected = SCRIPTED_FREE.get(game.id, {})
        if row.chapter.id in expected:
            test.assertEqual(row.scripted_free_character_ids, expected[row.chapter.id])
            test.assertFalse(row.coverage_required)
        else:
            test.assertFalse(row.scripted_free_character_ids)
    if options.require_chapter_coverage:
        test.assertTrue(result.coverage_feasible)
        test.assertTrue(all(row.covered for row in maps.values() if row.coverage_required))
    pairs = dict(result.eligible_support_partners)
    test.assertEqual(len(pairs), len(result.eligible_support_partners))
    for unit, partners in pairs.items():
        test.assertIn(unit, selected)
        test.assertFalse(by_id[unit].free)
        test.assertEqual(len(partners), len(set(partners)))
        for partner in partners:
            test.assertIn(partner, selected)
            test.assertNotEqual(unit, partner)
            test.assertIn(unit, pairs[partner])
            test.assertTrue(any(set(s.character_ids) == {unit, partner} for s in result.supports))
    for support in result.supports:
        test.assertTrue(set(support.character_ids) <= selected)
    if options.require_recruit_supports:
        test.assertTrue(all(pairs[unit] for unit in result.required_support_character_ids))
    else:
        test.assertFalse(result.required_support_character_ids)
    for route in result.routes:
        test.assertTrue(route.compatible_choices)
    classes = {unit_class.id for unit_class in game.classes}
    assignments = {assignment.character_id for assignment in result.class_assignments}
    test.assertEqual(len(assignments), len(result.class_assignments))
    test.assertTrue(assignments <= selected)
    for assignment in result.class_assignments:
        test.assertTrue(set(assignment.development_class_ids) <= classes)
    if result.engage:
        owners = [ring.character_id for ring in result.engage.emblems if ring.character_id]
        test.assertTrue(set(owners) <= selected)
        if options.randomize_classes or options.randomize_emblems:
            test.assertEqual(len(owners), len(result.engage.emblems))
        for path in result.engage.class_paths:
            for proficiency in path.learned_proficiencies:
                ring = next(r for r in result.engage.emblems if r.emblem_id == proficiency.emblem_id)
                test.assertEqual(ring.character_id, path.character_id)
    if result.fortunes_weave:
        details = result.fortunes_weave
        limited = [p.final_class_id for p in details.class_paths
                   if p.final_class_id == "dancer" or p.final_class_id in DIVINE_ITEMS]
        test.assertEqual(len(limited), len(set(limited)))
        gold = options.starting_gold
        items = Counter(options.starting_inventory)
        for action in details.budget.schedule:
            gold += action.gold_delta
            items.update(dict(action.item_deltas))
            test.assertGreaterEqual(gold, 0)
            test.assertTrue(all(amount >= 0 for amount in items.values()))
        test.assertEqual(gold, details.budget.gold_remaining)
        test.assertEqual({item: quantity for item, quantity in items.items() if quantity},
                         dict(details.budget.inventory))
        test.assertTrue(all(used <= available for _, used, available in details.budget.chapter_turns))
        if details.budget.conditional_requirements:
            test.assertFalse(details.budget.verified)
    if result.tower:
        test.assertTrue(set(result.tower.initial_character_ids + result.tower.late_character_ids) <= selected)
        test.assertEqual(len(set(result.tower.initial_character_ids)), result.tower.size)
    if result.valentia and result.valentia.thabes_character_ids:
        test.assertTrue(set(result.valentia.thabes_character_ids) <= selected)
        test.assertTrue({"alm", "celica"} & set(result.valentia.thabes_character_ids))
    if result.prologue_casualties:
        casualties = result.prologue_casualties
        losses = {casualties.decoy_character_id, *casualties.additional_loss_character_ids}
        test.assertFalse(selected & losses)


class ReleaseMatrixTests(unittest.TestCase):
    def test_all_campaigns_and_option_interactions(self):
        self.assertEqual(len(CAMPAIGNS), 28)
        for game, template in CAMPAIGNS:
            for seed in (0, 1, 2, 3, 12, 13, 22, 23):
                options = profiled_options(game, template, seed)
                with self.subTest(game=game.id, campaign=options.campaign, seed=seed):
                    result = draft(game, options)
                    assert_invariants(self, game, options, result)

    def test_previously_exhausted_recruit_support_draws(self):
        for game, template in CAMPAIGNS:
            seeds = {("fe9", "trial-maps"): (21, 42, 50, 66),
                     ("fe18", "dietrich"): (10, 42)}.get((game.id, template.campaign), ())
            for seed in seeds:
                options = profiled_options(game, template, seed)
                with self.subTest(game=game.id, campaign=template.campaign, seed=seed):
                    assert_invariants(self, game, options, draft(game, options))

    def test_native_retainer_and_lord_scope_regressions(self):
        options = FE7Options("hector", 12, include_lyn=True, require_retainers=True, require_recruit_supports=True, seed=42)
        assert_invariants(self, FE7, options, draft(FE7, options))
        options = FE11Options("normal", 12, require_retainers=True, required_characters=("jagen",), seed=42)
        assert_invariants(self, FE11, options, draft(FE11, options))
        for scope in ("royals", "protagonists"):
            options = FE14Options("birthright", 14, lord_scope=scope, require_lords=True,
                                  require_recruit_supports=True, seed=42)
            assert_invariants(self, FE14, options, draft(FE14, options))

    def test_required_and_excluded_roster_boundaries(self):
        for game, template in CAMPAIGNS:
            result = draft(game, template)
            required = result.drafted[0].characters[0].id
            absent = next(c.id for c in game.characters if c.slot_id not in {e.id for e in result.drafted + result.free})
            with self.subTest(game=game.id, campaign=template.campaign):
                options = replace(template, required_characters=(required,), excluded_characters=(absent,))
                assert_invariants(self, game, options, draft(game, options))
                with self.assertRaises(ValueError):
                    draft(game, replace(options, excluded_characters=(required,)))
                with self.assertRaises(ValueError):
                    draft(game, replace(template, team_size=len(game.characters) + 1))

    def test_all_campaigns_random_pool_and_round_trip(self):
        for game, template in CAMPAIGNS:
            options = replace(template, campaign="random", campaign_pool=(template.campaign,), seed=17)
            with self.subTest(game=game.id, campaign=template.campaign):
                restored = type(options)(**json.loads(json.dumps(asdict(options))))
                # JSON arrays are accepted by the API, even when the
                # original Python options use tuples.
                result = draft(game, options)
                self.assertEqual(result, draft(game, restored))
                self.assertEqual(result.campaign, template.campaign)
                assert_invariants(self, game, options, result)


@unittest.skipUnless(os.environ.get("FE_DRAFTER_STRESS_SEEDS"), "extended seeded release stress gate")
class ReleaseStressTests(unittest.TestCase):
    def test_seeded_campaign_stress(self):
        seeds = int(os.environ["FE_DRAFTER_STRESS_SEEDS"])
        games = set(os.environ.get("FE_DRAFTER_STRESS_GAMES", "").split(",")) - {""}
        completed = 0
        for game, template in CAMPAIGNS:
            if games and game.id not in games:
                continue
            for seed in range(seeds):
                options = profiled_options(game, template, seed)
                with self.subTest(game=game.id, campaign=options.campaign, seed=seed):
                    result = draft(game, options)
                    assert_invariants(self, game, options, result)
                    completed += 1
                    if seed in (0, seeds - 1):
                        self.assertEqual(result, draft(game, options))
            print("{} / {}: {} seeds".format(game.id, template.campaign, seeds), flush=True)
        print("Verified {} seeded drafts".format(completed))
