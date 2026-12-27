"""Independent reference checks for Fortune's Weave resource chronology."""

import random
import unittest

from fire_emblem_drafter import FE18, FE18Options, draft
from fire_emblem_drafter.games.fe18.budget import Ledger, renown_points, renown_level
from fire_emblem_drafter.games.fe18.classes import legal_classes, path_for
from fire_emblem_drafter.games.fe18.game import route_recruits
from fire_emblem_drafter.games.fe18.supports import FortuneSupport, attainable_ranks


class FortuneReleaseTests(unittest.TestCase):
    def test_license_stock_reference_and_future_reservations(self):
        # Documented Dagsion initial stock and refill limits, rather than
        # deriving expectations from the production shop catalog.
        rng = random.Random(113)
        for _ in range(30):
            ledger = Ledger("cai", FE18Options("cai", 1, starting_gold=100000, fresh_start=True))
            stock = 5
            for chapter in range(4, 13):
                if chapter > 4:
                    stock = min(5, stock + 3)
                quantity = rng.randint(0, stock)
                self.assertTrue(ledger.acquire("beginner-license", quantity, chapter, conditional=False))
                if quantity:
                    self.assertTrue(ledger.action(chapter, "Certify", items=(("beginner-license", -quantity),)))
                stock -= quantity
                remaining = sum(row[2] for row in ledger.stock("beginner-license", chapter))
                self.assertEqual(remaining, stock)
        ledger = Ledger("cai", FE18Options("cai", 1, starting_gold=6000, fresh_start=True))
        self.assertTrue(ledger.acquire("advanced-license", 2, 11, conditional=False))
        self.assertTrue(ledger.action(11, "Certify", items=(("advanced-license", -2),)))
        self.assertFalse(ledger.acquire("advanced-license", 2, 10, conditional=False))
        self.assertEqual(ledger.finish().gold_remaining, 0)

    def test_quest_completion_cannot_be_spent_in_the_past(self):
        options = FE18Options("salvation", 1, starting_gold=100000, include_limited_classes=True)
        ledger = Ledger("salvation", options)
        self.assertTrue(ledger.quest("q-079", 4))
        original = ledger.finish()
        self.assertFalse(ledger.quest("q-079", 2))
        self.assertFalse(ledger.quest("q-089", 2))
        self.assertEqual(original, ledger.finish())
        recruit = route_recruits("cai")["cai"]
        path = path_for("cai", recruit, "bardinger", "war-monk", "salvation", options, random.Random(42), ledger, 2, set())
        self.assertIsNotNone(path)
        self.assertGreaterEqual(path.steps[-1].planned_chapter, 4)
        self.assertGreaterEqual(ledger.completed_at["q-089"], ledger.completed_at["q-079"])
        self.assertTrue(ledger.quest("q-079", 5))
        self.assertEqual(ledger.completed_at["q-079"], 4)

    def test_divine_gate_and_dancer_release_windows(self):
        options = FE18Options("salvation", 1, starting_gold=100000, include_limited_classes=True)
        ledger = Ledger("salvation", options)
        self.assertTrue(ledger.action(5, "Recover temple keys", turns=20, conditional="Verify temple travel."))
        ledger.complete("diadem-keys", 5)
        path = path_for("cai", route_recruits("cai")["cai"], "sentinel", "the-trident", "salvation",
                        options, random.Random(42), ledger, 2, set())
        self.assertIsNotNone(path)
        self.assertEqual(path.steps[-1].planned_chapter, 5)
        self.assertEqual(path.steps[-1].certification_item, "trident")
        self.assertFalse(ledger.finish().verified)
        options = FE18Options("leda", 1, starting_gold=100000, starting_renown_points=10800,
                              include_limited_classes=True, completed_quests=("q-043",))
        ledger = Ledger("leda", options)
        self.assertTrue(ledger.quest("q-043", 9))
        path = path_for("leda", route_recruits("leda")["leda"], "myrmidon", "dancer", "leda",
                        options, random.Random(42), ledger, 2, set())
        self.assertIsNotNone(path)
        self.assertEqual(path.steps[-1].planned_chapter, 9)
        self.assertIn("q-043", path.steps[-1].quest_ids)
        self.assertEqual(ledger.completed_at["q-043"], 9)

    def test_fresh_class_restrictions_and_cost(self):
        options = FE18Options("dietrich", 1, fresh_start=True, starting_gold=100000,
                              starting_renown_points=10800, starting_inventory={"magic-echo-shard": 200})
        recruit = route_recruits("dietrich")["dietrich"]
        classes = set(legal_classes("dietrich", recruit, "dietrich", options, "m"))
        self.assertIn("blacksmith", classes)
        self.assertNotIn("caladrius", classes)
        self.assertNotIn("wing-soldier", classes)
        self.assertNotIn("dancer", classes)
        ledger = Ledger("dietrich", options)
        path = path_for("dietrich", recruit, "myrmidon", "blacksmith", "dietrich",
                        options, random.Random(3), ledger, 2, set())
        self.assertIsNotNone(path)
        self.assertEqual(path.final_class_id, "blacksmith")
        self.assertEqual(0, ledger.items["magic-echo-shard"])
        self.assertEqual(1, sum(action.action == "Upgrade ten D-rank combat arts" for action in ledger.actions))
        self.assertFalse(ledger.finish().verified)
        self.assertEqual(renown_points(2), 800)
        self.assertEqual(renown_points(8), 6800)
        self.assertEqual(renown_level(6799), 7)

    def test_explicit_prior_records_and_quest_report_timing(self):
        options = FE18Options("salvation", 5, seed=42, require_lords=True,
                              prior_recruits={"cai": ("cai", "peter", "tialla")},
                              completed_routes=("cai",))
        result = draft(FE18, options)
        self.assertEqual(result.fortunes_weave.completed_routes, ("cai",))
        self.assertFalse({"dietrich", "theodora", "leda"} & {c.id for c in result.characters})
        with self.assertRaises(ValueError):
            draft(FE18, FE18Options("salvation", 5, prior_recruits={"cai": ("dietrich",)}))
        with self.assertRaises(ValueError):
            draft(FE18, FE18Options("salvation", 5, prior_drafts=("invalid",)))
        result = draft(FE18, FE18Options("salvation", 8, seed=42, required_characters=("centurio",),
                                        randomize_classes=True, include_limited_classes=True))
        times = dict(result.fortunes_weave.budget.quest_completion_chapters)
        self.assertIn("q-079", times)
        for report in result.chapter_coverage:
            if report.chapter.id.startswith("salvation:quest:") and report.chapter in result.required_chapters:
                quest = report.chapter.id.split(":")[-1]
                self.assertEqual(int(report.chapter.number), times[quest])

    def test_support_windows_and_invalid_bonus_requests(self):
        result = draft(FE18, FE18Options("leda", 7, seed=42, require_retainers=True,
                                        required_characters=("leda", "sirocco")))
        support = next(row for row in result.supports if set(row.character_ids) == {"leda", "sirocco"})
        self.assertTrue(attainable_ranks(support, "leda", {"leda", "sirocco"}))
        with self.assertRaises(ValueError):
            support.combat_bonus("not-a-partner", 3)
        with self.assertRaises(ValueError):
            support.combat_bonus("leda", 0)
        self.assertIsNotNone(support.combat_bonus("leda", 1))

    def test_conversation_route_and_recruitment_deadlines(self):
        pair = ("leda", "sirocco")
        support = FortuneSupport(pair, ("", ""), (), conversation_ranks=("C", "B", "A", "S"),
                                 conversation_conditions=(("B", "Leda", "Part 1 Chapters 1–8", "Mu present"),))
        self.assertEqual(attainable_ranks(support, "leda", set(pair) | {"mu"}, {"sirocco": 8}), ("C", "B", "A"))
        self.assertEqual(attainable_ranks(support, "leda", set(pair) | {"mu"}, {"sirocco": 9}), ("C",))
        self.assertEqual(attainable_ranks(support, "leda", set(pair), {"sirocco": 8}), ("C",))
        self.assertEqual(attainable_ranks(support, "cai", set(pair) | {"mu"}), ("C",))
        self.assertEqual(attainable_ranks(support, "salvation", set(pair) | {"mu"}), ("C",))
        self.assertIsNotNone(support.combat_bonus("leda", 5))

    def test_timed_quest_must_finish_before_deadline(self):
        options = FE18Options("cai", 1, fresh_start=True)
        ledger = Ledger("cai", options)
        self.assertTrue(ledger.action(10, "Prior activity", turns=41))
        self.assertFalse(ledger.quest("para-bertrand", 10))
        self.assertNotIn("para-bertrand", ledger.completed_at)
        early = Ledger("cai", options)
        self.assertTrue(early.action(10, "Prior activity", turns=40))
        self.assertTrue(early.quest("para-bertrand", 10))
        self.assertEqual(early.completed_at["para-bertrand"], 10)

    def test_certification_resource_and_renown_failures(self):
        recruit = route_recruits("cai")["cai"]
        options = FE18Options("cai", 1, fresh_start=True, starting_gold=0)
        ledger = Ledger("cai", options)
        self.assertIsNone(path_for("cai", recruit, "gladiator", "warrior", "cai", options,
                                   random.Random(42), ledger, 1, set()))
        options = FE18Options("salvation", 1, starting_gold=100000)
        ledger = Ledger("salvation", options)
        path = path_for("cai", recruit, "sentinel", "elephant-rider", "salvation", options,
                        random.Random(42), ledger, 2, set())
        self.assertIsNotNone(path)
        self.assertEqual(path.steps[-1].certification_item, "elephant-license")
        self.assertIn("q-083", ledger.completed_at)
        options = FE18Options("salvation", 1, starting_gold=100000, include_limited_classes=True)
        ledger = Ledger("salvation", options)
        from fire_emblem_drafter.games.fe18.calendar import windows
        for chapter in (4, 5, 6):
            for offset, length, _ in windows("salvation", chapter):
                self.assertTrue(ledger.action(chapter, "Reserve all time", turns=length, at=offset))
        self.assertIsNone(path_for("cai", recruit, "sentinel", "the-trident", "salvation", options,
                                   random.Random(42), ledger, 2, set()))
