import unittest
from dataclasses import replace
from collections import Counter

from fire_emblem_drafter import FE18, FE18Options, draft
from fire_emblem_drafter.games.fe18.budget import DIVINE_ITEMS, Ledger
from fire_emblem_drafter.games.fe18.game import ROUTES, route_recruits
from fire_emblem_drafter.games.fe18.calendar import TURNS, action_date, weekly_turns


class FortuneDraftTests(unittest.TestCase):
    def test_auto_recruits_and_free_lord(self):
        for route in ROUTES:
            options = FE18Options(route, 6, require_auto_recruits=True, require_lords=True,
                                  lords_count_toward_size=False, seed=42)
            result = draft(FE18, options)
            required = {unit for unit, row in route_recruits(route).items() if row.method in ("auto", "tutorial")}
            self.assertTrue(required <= {entry.id for entry in result.drafted})
            self.assertEqual([entry.id for entry in result.free], [route])
            self.assertEqual(result.team_size, 6)
            self.assertTrue(result.coverage_feasible)
            self.assertEqual(len([row for row in result.chapter_coverage if not row.chapter.optional]), 18)
            with self.assertRaises(ValueError):
                draft(FE18, replace(options, team_size=1))

    def test_support_rule_and_seed(self):
        options = FE18Options("cai", 8, require_auto_recruits=True, require_recruit_supports=True,
                              randomize_classes=True, seed=42)
        result = draft(FE18, options)
        self.assertEqual(result, draft(FE18, options))
        partners = dict(result.fortunes_weave.support_partners)
        for row in result.fortunes_weave.recruitments:
            if row.method == "optional":
                self.assertTrue(partners[row.character_id])
        for support in result.supports:
            self.assertTrue(all(unit in partners for unit in support.character_ids))
            self.assertIsNotNone(support.combat_bonus(support.character_ids[0], 5))

    def test_dates_items_and_resources(self):
        result = draft(FE18, FE18Options("cai", 3, required_characters=("cai", "nydine", "nuzzuo"), seed=42))
        entries = {r.character_id: r for r in result.fortunes_weave.recruitments}
        self.assertEqual(entries["nuzzuo"].first_contact_date, "1449-07-01")
        self.assertGreaterEqual(entries["nuzzuo"].planned_chapter, 7)
        self.assertEqual(entries["nuzzuo"].items[0].quantity, 3)
        self.assertTrue(entries["nydine"].items[0].locations)
        budget = result.fortunes_weave.budget
        self.assertFalse(budget.verified)
        self.assertTrue(all(used <= total for _, used, total in budget.chapter_turns))
        balance = 0
        for action in budget.schedule:
            balance += action.gold_delta
            self.assertGreaterEqual(balance, 0)
        self.assertEqual(balance, budget.gold_remaining)

    def test_limited_classes_and_prior_draft(self):
        earlier = draft(FE18, FE18Options("cai", 5, require_lords=True, seed=42))
        options = FE18Options("salvation", 8, require_lords=True, prior_drafts=(earlier,),
                              randomize_classes=True, include_limited_classes=True, seed=42)
        result = draft(FE18, options)
        details = result.fortunes_weave
        self.assertEqual(details.completed_routes, ("cai",))
        limited = [p.final_class_id for p in details.class_paths if p.final_class_id in DIVINE_ITEMS or p.final_class_id == "dancer"]
        self.assertTrue(limited)
        self.assertEqual(len(limited), len(set(limited)))
        self.assertEqual(len([row for row in result.chapter_coverage if not row.chapter.optional]), 11)
        self.assertTrue(result.coverage_feasible)
        self.assertTrue(set(p.character_id for p in details.class_paths) <=
                        {e.id for e in earlier.drafted + earlier.free} | {"eshmel", "troy", "hong-hua", "centurio", "aswan", "tahonia"})
        with self.assertRaises(ValueError):
            draft(FE18, replace(options, prior_drafts=(earlier, earlier)))

    def test_random_campaign_and_validation(self):
        options = FE18Options("random", 5, campaign_pool=("cai", "leda"), seed=42)
        self.assertIn(draft(FE18, options).campaign, options.campaign_pool)
        for invalid in (replace(options, campaign_pool=()), replace(options, campaign_pool=("unknown",)),
                        replace(options, starting_gold=-1), replace(options, avatar_gender="unknown"),
                        replace(options, completed_quests=("unknown",)), replace(options, completed_routes=("unknown",)),
                        replace(options, route_choices={"route": "cai"})):
            with self.assertRaises(ValueError):
                draft(FE18, invalid)
        with self.assertRaises(ValueError):
            draft(FE18, FE18Options("cai", 1, required_characters=("nuzzuo",), seed=42))
        result = draft(FE18, FE18Options("cai", 1, required_characters=("nuzzuo",),
                                        require_chapter_coverage=False, seed=42))
        self.assertFalse(result.coverage_feasible)

    def test_all_snapshot_resource_timelines(self):
        from tests.test_snapshots import CASES
        for name, game, options in CASES:
            if game != FE18:
                continue
            with self.subTest(case=name):
                budget = draft(game, options).fortunes_weave.budget
                gold = options.starting_gold
                inventory = Counter(options.starting_inventory)
                for action in budget.schedule:
                    gold += action.gold_delta
                    inventory.update(dict(action.item_deltas))
                    self.assertGreaterEqual(gold, 0, action)
                    self.assertTrue(all(amount >= 0 for amount in inventory.values()), action)
                self.assertEqual(gold, budget.gold_remaining)
                self.assertEqual({k: v for k, v in inventory.items() if v}, dict(budget.inventory))
                self.assertTrue(all(used <= capacity for _, used, capacity in budget.chapter_turns))

    def test_calendar_and_ledger(self):
        self.assertEqual(action_date("cai", 4, TURNS["cai"][3])[:10], "1449-03-07")
        self.assertEqual(action_date("cai", 1, 0), "")
        self.assertEqual(weekly_turns("cai", 1), ())
        ledger = Ledger("cai", FE18Options("cai", 1, starting_gold=2000, fresh_start=True))
        self.assertFalse(ledger.acquire("unknown", 1, 5))
        self.assertFalse(ledger.acquire("beginner-license", 1, 3, conditional=False))
        self.assertTrue(ledger.acquire("beginner-license", 2, 4, conditional=False))
        self.assertFalse(ledger.action(4, "too much", gold=-10000))
        self.assertFalse(ledger.action(4, "too long", turns=1000))
        self.assertTrue(ledger.action(4, "certify", items=(("beginner-license", -2),)))
        self.assertTrue(ledger.action(6, "future reward", items=(("specialty-license", 1),)))
        self.assertFalse(ledger.action(5, "premature certification", items=(("specialty-license", -1),)))
        self.assertTrue(ledger.action(6, "certify", items=(("specialty-license", -1),)))
        self.assertEqual(ledger.finish().gold_remaining, 1400)


if __name__ == "__main__":
    unittest.main()
