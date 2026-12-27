"""Source-derived regressions for the expanded Fortune's Weave planner."""
import unittest
from dataclasses import replace

from fire_emblem_drafter import FE18, FE18Options, draft
from fire_emblem_drafter.games.fe18.budget import Ledger
from fire_emblem_drafter.games.fe18.calendar import TURNS, action_date, contact_turn, fit_turn, windows
from fire_emblem_drafter.games.fe18.gift_data import GIFT_CHOICES
from fire_emblem_drafter.games.fe18.recruit_support import gift_points, meal_points, meal_price, pair_affinity
from fire_emblem_drafter.games.fe18.skill_data import PERSONAL
from fire_emblem_drafter.games.fe18.travel import GRAPH, LAND, NODES, distance, leg, outing
from fire_emblem_drafter.games.fe18.travel_data import PLACES, ROAD_CHAINS, COACH_CONNECTIONS


class UpdatedFortuneDataTests(unittest.TestCase):
    def test_all_three_previously_partial_learnsets(self):
        for unit in ("peppe", "klapka", "anna"):
            with self.subTest(unit=unit):
                rows = PERSONAL[unit][2]
                self.assertEqual(len(rows), 33)
                self.assertEqual(len({(skill, rank) for skill, rank, _, _ in rows}), 33)
                self.assertEqual(sum(kind == "spell" for _, _, _, kind in rows), 8)
        self.assertIn(("bow", "A", "Leaden Draw", "combat-art"), PERSONAL["klapka"][2])
        self.assertIn(("white-magic", "A", "Warp", "spell"), PERSONAL["anna"][2])
        self.assertIn(("black-magic", "A", "Ice Blade", "spell"), PERSONAL["peppe"][2])

    def test_calendar_split_periods_and_recruitment_dates(self):
        self.assertEqual(TURNS["salvation"], (0, 52, 68, 112, 152, 84))
        self.assertEqual(action_date("salvation", 2, 0)[:10], "1454-02-01")
        self.assertEqual(action_date("salvation", 2, 36)[:10], "1454-02-11")
        self.assertEqual(action_date("salvation", 2, 52)[:10], "1454-02-15")
        self.assertEqual(fit_turn("salvation", 2, 35, 3), 36)
        self.assertIsNone(fit_turn("salvation", 2, 51, 2))
        self.assertEqual(contact_turn("salvation", 2, 0, "02-11"), 36)
        self.assertEqual(len(windows("dietrich", 8)), 2)
        self.assertEqual(action_date("cai", 3, 32)[:10], "1449-02-28")
        self.assertEqual(action_date("leda", 7, 120)[:10], "1449-06-28")

    def test_exact_support_formulas_and_costs(self):
        self.assertEqual([gift_points("like", rarity) for rarity in (0, 50, 100)], [65, 98, 130])
        self.assertEqual(gift_points("neutral", 50), 60)
        self.assertEqual(gift_points("dislike", 100, birthday=True), 140)
        self.assertEqual(gift_points("dislike"), 0)
        with self.assertRaises(ValueError):
            gift_points("like", 19)
        self.assertEqual(meal_points("favorite", "neutral", 5, 2), 135)
        self.assertEqual(meal_points("neutral", "favorite", 5, 2), 135)
        self.assertEqual(meal_points("dislike", "dislike", 9, 4), 120)
        self.assertEqual(meal_points("like", "like", 1, 4, 200), 320)
        self.assertEqual(pair_affinity("cai", "eshmel"), 4)
        self.assertEqual(meal_price("1449-09-06T12:00", "cai", 40), 150)
        self.assertEqual(meal_price("1449-09-02T12:00", "cai"), 150)
        self.assertEqual(meal_price("1449-09-04T12:00", "cai", 40), 180)
        self.assertEqual(meal_price("1454-06-06T12:00", "salvation"), 150)
        self.assertGreaterEqual(len(GIFT_CHOICES), 50)
        gift, price = GIFT_CHOICES["peter"][0]
        options = FE18Options("cai", 1, starting_gold=1000, starting_inventory={gift: 1})
        ledger = Ledger("cai", options)
        self.assertTrue(ledger.give_gift("peter", 4, 0))
        self.assertEqual(ledger.gold, 1000)
        self.assertEqual(ledger.points["peter"], 65)
        self.assertTrue(ledger.give_gift("peter", 4, 0))
        self.assertEqual(ledger.gold, 1000 - price)
        self.assertEqual(ledger.used[4], 0)

    def test_graph_inventory_and_carriage_fares(self):
        self.assertEqual(len(PLACES), 310)
        self.assertEqual(len(ROAD_CHAINS), 717)
        self.assertEqual(len(GRAPH), 864)
        self.assertEqual(sum(map(len, GRAPH.values())) // 2, 954)
        self.assertTrue(all(right in GRAPH[left] and left in GRAPH[right]
                            for _, chain in ROAD_CHAINS for left, right in zip(chain, chain[1:])))
        start, end = NODES["dagsion"], NODES["elissa pass"]
        self.assertEqual(distance(start, end, "salvation", 1, (), False), 5)
        self.assertEqual(outing(("Dagsion", "Elissa Pass"), "salvation", 1, battle=True), (7, 0))
        self.assertEqual(outing(("Dagsion", "Arena"), "cai", 2), (0, 0))
        self.assertIsNone(outing(("Unknown location",), "cai", 2))
        source, target, fare = next(row for row in COACH_CONNECTIONS if row[2] == 100)
        self.assertEqual(leg(NODES[source.casefold()], NODES[target.casefold()], "dietrich", 12, (), True), (1, fare))

    def test_anna_cost_discount_and_already_cleared_shop(self):
        options = FE18Options("salvation", 2, required_characters=("eshmel", "anna"), seed=42)
        for adjustment, expected in (({}, 120000), ({"item_purchase_discount": 30}, 84000), ({"anna_shop_cleared": True}, 0)):
            with self.subTest(adjustment=adjustment):
                result = draft(FE18, replace(options, **adjustment))
                anna = next(row for row in result.fortunes_weave.recruitments if row.character_id == "anna")
                self.assertEqual(anna.gold, expected)
                self.assertEqual(anna.first_contact_date, "1454-02-01")
                self.assertEqual(anna.planned_chapter, 2)
                purchase = next(row for row in result.fortunes_weave.budget.schedule if row.action == "Recruit anna")
                self.assertEqual(purchase.gold_delta, -expected)
        for adjustment in ({"item_purchase_discount": 15}, {"dining_discount": 30}):
            with self.assertRaises(ValueError):
                draft(FE18, replace(options, **adjustment))

    def test_quest_acceptance_prerequisites_and_relief(self):
        fresh = Ledger("cai", FE18Options("cai", 1, fresh_start=True))
        self.assertFalse(fresh.quest("q-013", 4))
        inherited = Ledger("cai", FE18Options("cai", 1, completed_routes=("dietrich",)))
        self.assertTrue(inherited.quest("q-013", 4))
        ledger = Ledger("salvation", FE18Options("salvation", 1, starting_gold=100000))
        self.assertTrue(ledger.quest("q-079", 2))
        self.assertEqual(ledger.finish().relief_points, 100)
        self.assertEqual(sum(row.relief_delta for row in ledger.actions), 100)
        ledger = Ledger("cai", FE18Options("cai", 1, starting_renown_points=10000))
        ledger.temple_audiences(5, 0, ledger.capacity(5))
        ledger.temple_audiences(6, 0, ledger.capacity(6))
        self.assertLessEqual(len(ledger.audiences), 24)
        self.assertTrue(ledger.audiences)
        self.assertTrue(all(row.turns_used == 0 for row in ledger.actions))
        self.assertLessEqual(ledger.renown, 10800)
