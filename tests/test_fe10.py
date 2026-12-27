import itertools
import random
import unittest

from fire_emblem_drafter import FE7, FE8, FE9, FE10, DraftOptions, draft
from fire_emblem_drafter.drafting.coverage import covering_quota_slots
from fire_emblem_drafter.games.fe10.data import (
    ARMIES, COMMANDERS, FLEXIBLE_UNITS, HERONS, TOWER_MANDATORY, TOWER_MAPS,
)
from fire_emblem_drafter.games.fe10.drafting import _army_requirements, _satisfies
from fire_emblem_drafter.games.fe10.supports import support_bonus
from fire_emblem_drafter.models import SupportBonus


def coverage(result):
    return {chapter.chapter.number: chapter for chapter in result.chapter_coverage}


class FE10DataTests(unittest.TestCase):
    def test_roster_and_maps(self):
        self.assertEqual(len(FE10.characters), 73)
        self.assertEqual(len(FE10.chapters), 43)
        self.assertEqual({c.id for c in FE10.characters if c.is_lord}, COMMANDERS)
        self.assertEqual(len(FE10.supports), 2485)
        self.assertEqual(len(FE10.innate_supports), 43)
        chapters = {chapter.number: chapter for chapter in FE10.chapters}
        self.assertEqual(set(chapters["1-p"].available_character_ids), {"micaiah", "edward", "leonardo"})
        self.assertEqual(chapters["1-9"].available_character_ids, ("micaiah",))
        for map_id in ("1-9", "1-e", "3-6"):
            self.assertEqual(chapters[map_id].free_guest_character_ids, ("black-knight",))
        self.assertEqual(set(chapters["2-1"].available_character_ids), {"brom", "nephenee", "heather"})
        self.assertNotIn("ilyana", chapters["3-6"].available_character_ids)
        self.assertIn("ilyana", chapters["3-2"].available_character_ids)
        self.assertNotIn("tauroneo", chapters["1-7"].available_character_ids)
        self.assertNotIn("tormod", chapters["4-1"].available_character_ids)
        self.assertIn("tormod", chapters["4-4"].available_character_ids)
        self.assertNotIn("geoffrey", chapters["4-2"].available_character_ids)
        self.assertIn("geoffrey", chapters["4-5"].available_character_ids)
        for _, first, second, capacity, fixed, *_ in ARMIES:
            self.assertEqual(len(fixed) + capacity, 20)
            self.assertTrue(set(chapters[first].available_character_ids)
                            <= set(chapters[second].available_character_ids))
        self.assertLessEqual(len(FLEXIBLE_UNITS), sum(army[3] for army in ARMIES))

    def test_buddy_bonuses(self):
        self.assertEqual(support_bonus("earth", "earth", "A"), SupportBonus(avoid=45))
        self.assertEqual(support_bonus("heaven", "heaven", "A"), SupportBonus(hit=54))
        self.assertEqual(support_bonus("fire", "earth", "C"), SupportBonus(attack=1, hit=3, avoid=8))
        self.assertEqual(support_bonus("water", "dark", "A"), SupportBonus(attack=3, defense=2, avoid=8))
        starting = next(s for s in FE10.supports if set(s.character_ids) == {"micaiah", "sothe"})
        self.assertEqual(starting.starting_rank, "A")
        self.assertTrue(all("black-knight" not in s.character_ids and "lehran" not in s.character_ids
                            for s in FE10.supports))

    def test_distinct_army_coverage_and_bounded_quota_search(self):
        requirements = _army_requirements(FE10.chapters)
        self.assertFalse(_satisfies(requirements, {"micaiah", "haar"}))
        self.assertTrue(_satisfies(requirements, {"micaiah", "ike", "haar"}))
        self.assertTrue(_satisfies(requirements, {"haar", "boyd", "jill"}))
        self.assertFalse(_satisfies(requirements, {"haar", "boyd"}))
        self.assertFalse(_satisfies(requirements, {"micaiah", "ike", "geoffrey"}))
        # One slot cannot count twice towards a minimum count.
        quotas = [({"a", "b"}, 2), ({"b", "c"}, 1)]
        self.assertIsNone(covering_quota_slots(quotas, set(), 1, random.Random(1)))
        self.assertEqual(covering_quota_slots(quotas, set(), 2, random.Random(1)), {"a", "b"})
        self.assertEqual(covering_quota_slots(quotas, {"a"}, 1, random.Random(1)), {"b"})


class FE10DraftTests(unittest.TestCase):
    def test_seeded_default_drafts_and_maximum_roster(self):
        for seed in range(8):
            options = DraftOptions("story", 15, seed=seed)
            result = draft(FE10, options)
            self.assertEqual(result, draft(FE10, options))
            self.assertEqual(result.team_size, 15)
            self.assertEqual(len(result.chapter_coverage), 43)
            self.assertTrue(result.coverage_feasible)
            self.assertTrue(all(c.covered for c in result.chapter_coverage if c.coverage_required))
            self.assertEqual(coverage(result)["1-9"].scripted_free_character_ids, ("micaiah", "black-knight"))
            self.assertFalse(coverage(result)["1-9"].coverage_required)
            self.assertFalse({"black-knight", "pelleas", "lehran"} & {c.id for c in result.characters})
        self.assertEqual(draft(FE10, DraftOptions("story", 70)).team_size, 70)
        with self.assertRaises(ValueError):
            draft(FE10, DraftOptions("story", 71))
        self.assertEqual(draft(FE10, DraftOptions("story", 72, new_game_plus=True)).team_size, 72)

    def test_coverage_and_army_candidates(self):
        options = DraftOptions("story", 5, required_characters=(
            "micaiah", "titania", "leanne", "nephenee", "geoffrey",
        ))
        result = draft(FE10, options)
        maps = coverage(result)
        self.assertTrue(result.coverage_feasible)
        # Nephenee must cover Hawk's first map since Geoffrey arrives later.
        self.assertEqual(maps["4-2"].usable_character_ids, ("nephenee",))
        self.assertNotIn("nephenee", maps["4-p"].usable_character_ids)
        self.assertNotIn("nephenee", maps["4-1"].usable_character_ids)
        self.assertIn("geoffrey", maps["4-5"].usable_character_ids)
        without_micaiah = draft(FE10, DraftOptions("story", 15, excluded_characters=("micaiah",), seed=42))
        self.assertTrue(without_micaiah.coverage_feasible)
        self.assertNotIn("micaiah", {c.id for c in without_micaiah.characters})
        with self.assertRaises(ValueError):
            draft(FE10, DraftOptions("story", 10, required_characters=("black-knight",)))
        result = draft(FE10, DraftOptions("story", 1, required_characters=("haar",),
                                          require_chapter_coverage=False))
        self.assertFalse(result.coverage_feasible)
        self.assertTrue(coverage(result)["1-9"].covered)
        self.assertTrue(coverage(result)["4-2"].covered)

    def test_route_scenarios_and_recruitment_timing(self):
        for jill, zihark in itertools.product(("stay", "early", "late"), repeat=2):
            with self.subTest(jill=jill, zihark=zihark):
                result = draft(FE10, DraftOptions(
                    "story", 12, required_characters=("jill", "zihark"),
                    route_choices={"jill-defection": "jill-" + jill,
                                   "zihark-defection": "zihark-" + zihark},
                ))
                maps = coverage(result)
                self.assertTrue(all(s.required for s in result.routes))
                for unit, choice in (("jill", jill), ("zihark", zihark)):
                    self.assertIn(unit, maps["3-6"].usable_character_ids)
                    self.assertEqual(unit in maps["3-7"].usable_character_ids, choice == "early")
                    self.assertEqual(unit in maps["3-12"].usable_character_ids, choice != "early")
                    self.assertEqual(unit in maps["3-e"].usable_character_ids, choice != "stay")
                self.assertTrue(all(c.covered for c in result.chapter_coverage if c.coverage_required))
        result = draft(FE10, DraftOptions("story", 5, require_chapter_coverage=False))
        self.assertEqual([len(r.compatible_choices) for r in result.routes], [3, 3])

    def test_lord_scopes_and_counting(self):
        for scope, count in (("protagonists", 2), ("commanders", 7)):
            for counted in (True, False):
                result = draft(FE10, DraftOptions("story", 12, require_lords=True,
                    lord_scope=scope, lords_count_toward_size=counted, seed=8))
                ids = {c.id for c in result.characters}
                self.assertTrue((COMMANDERS if count == 7 else {"ike", "micaiah"}) <= ids)
                self.assertEqual(len(result.free), 0 if counted else count)
                self.assertEqual(result.team_size, 12)
        with self.assertRaises(ValueError):
            draft(FE10, DraftOptions("story", 6, require_lords=True))

    def test_tower_subset_and_late_arrivals(self):
        for size in (7, 12, 17):
            result = draft(FE10, DraftOptions("story", 22, tower_size=size, new_game_plus=True,
                required_characters=("nasir", "gareth", "lehran", "rafiel", "leanne", "reyson"), seed=10))
            initial = set(result.tower.initial_character_ids)
            self.assertEqual(result.tower.size, size)
            self.assertTrue(TOWER_MANDATORY <= initial)
            self.assertEqual(len(initial & HERONS), 1)
            self.assertTrue(initial <= {c.id for c in result.characters})
            self.assertEqual(set(result.tower.late_character_ids), {"nasir", "gareth", "lehran"})
            maps = coverage(result)
            self.assertEqual(set(maps["4-e-1"].usable_character_ids), initial)
            self.assertEqual(set(maps["4-e-4"].usable_character_ids), initial | {"nasir", "gareth"})
            self.assertEqual(set(maps["4-e-5"].usable_character_ids), initial | {"nasir", "gareth", "lehran"})
            self.assertTrue(all(maps[number].covered for number in TOWER_MAPS))
        result = draft(FE10, DraftOptions("story", 22, include_tower=True, seed=5))
        self.assertEqual(result.tower.size, 17)
        result = draft(FE10, DraftOptions("story", 4, include_tower=True,
            require_chapter_coverage=False, lords_count_toward_size=False,
            required_characters=("rafiel", "nasir", "gareth", "brom", "haar")))
        self.assertEqual(result.team_size, 4)
        self.assertEqual(len(result.free), 7)
        self.assertEqual(result.tower.size, 9)
        self.assertEqual(set(result.tower.late_character_ids), {"nasir", "gareth"})

    def test_tower_impossible_options(self):
        for kwargs in (
            {"tower_size": 6}, {"tower_size": 18}, {"tower_size": True},
            {"tower_size": 17, "team_size": 16},
            {"include_tower": True, "excluded_characters": ("ena",)},
            {"include_tower": True, "excluded_characters": tuple(HERONS)},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                options = {"campaign": "story", "team_size": 20}
                options.update(kwargs)
                draft(FE10, DraftOptions(**options))

    def test_new_game_plus(self):
        for unit in ("pelleas", "lehran"):
            with self.assertRaises(ValueError):
                draft(FE10, DraftOptions("story", 12, required_characters=(unit,)))
        result = draft(FE10, DraftOptions("story", 12, new_game_plus=True,
            required_characters=("pelleas", "lehran")))
        maps = coverage(result)
        self.assertIn("pelleas", maps["4-2"].usable_character_ids)
        self.assertNotIn("lehran", maps["4-e-4"].usable_character_ids)
        self.assertIn("lehran", maps["4-e-5"].usable_character_ids)
        self.assertTrue(all(c.recruitment_requirement for c in result.characters if c.id in ("pelleas", "lehran")))

    def test_buddy_and_bond_pool_with_transfers(self):
        result = draft(FE10, DraftOptions("story", 8, new_game_plus=True,
            required_characters=("micaiah", "sothe", "oscar", "tanith", "ike", "soren", "sanaki", "lehran"),
            require_chapter_coverage=False,
            transferred_a_supports=(("oscar", "tanith"), ("ike", "soren"))))
        pair = frozenset(("micaiah", "sothe"))
        self.assertEqual(next(s for s in result.supports if frozenset(s.character_ids) == pair).starting_rank, "A")
        bonds = {frozenset(s.character_ids): s for s in result.innate_supports}
        self.assertEqual(bonds[frozenset(("oscar", "tanith"))].critical_avoid_bonus, 5)
        self.assertEqual(bonds[frozenset(("ike", "soren"))].critical_bonus, 5)
        self.assertEqual(bonds[frozenset(("sanaki", "lehran"))].critical_bonus, 10)
        self.assertFalse(any("lehran" in s.character_ids for s in result.supports))
        for pairs in ((("ike", "boyd"),), (("ike", "soren"), ("ike", "oscar"))):
            with self.assertRaises(ValueError):
                draft(FE10, DraftOptions("story", 12, transferred_a_supports=pairs))
        for game in (FE7, FE8, FE9):
            self.assertTrue(all(s.critical_avoid_bonus == 0 for s in game.innate_supports))

    def test_incompatible_game_options(self):
        with self.assertRaises(ValueError):
            draft(FE10, DraftOptions("story", 12, include_postlude=True))
        with self.assertRaises(ValueError):
            draft(FE10, DraftOptions("story", 12, lord_scope="unknown"))
        with self.assertRaises(ValueError):
            draft(FE9, DraftOptions("story", 12, include_tower=True))


if __name__ == "__main__":
    unittest.main()
