import unittest

from fire_emblem_drafter import DraftOptions, FE8, draft
from fire_emblem_drafter.models import SupportBonus


def character_ids(result):
    return {character.id for character in result.characters}


class FE8DataTests(unittest.TestCase):
    def test_story_and_postlude_data(self):
        self.assertEqual(len(FE8.characters), 43)
        self.assertEqual(len(FE8.supports), 83)
        bonus = {character.id for character in FE8.characters if character.postlude_unlock}
        self.assertEqual(bonus, {"caellach", "orson", "riev", "ismaire", "selena", "glen", "hayden", "valter", "fado", "lyon"})
        for character in FE8.characters:
            if character.id in bonus:
                self.assertFalse(character.support_partner_ids)
                self.assertFalse(character.recruitment_chapter_ids)
        for campaign in FE8.campaigns:
            maps = [chapter for chapter in FE8.chapters if chapter.campaign == campaign]
            self.assertEqual(len(maps), 18 if campaign == FE8.postlude_campaign else 24)
        self.assertEqual(len({frozenset(pair.character_ids) for pair in FE8.supports}), 83)

    def test_temporary_availability_and_different_join_chapters(self):
        chapters = {chapter.id: chapter for chapter in FE8.chapters}
        for campaign, other_lord in (("eirika", "ephraim"), ("ephraim", "eirika")):
            def available(number):
                return set(chapters[f"{campaign}:{number}"].available_character_ids)
            self.assertEqual(available("p"), {"eirika", "seth"})
            self.assertEqual(available("1"), {"eirika", "seth", "franz", "gilliam"})
            self.assertTrue({"vanessa", "moulder"} <= available("2"))
            self.assertEqual(available("5x"), {"ephraim", "forde", "kyle"})
            self.assertEqual(chapters[f"{campaign}:5x"].free_guest_character_ids, ("orson",))
            for number in ("6", "7"):
                self.assertFalse({"ephraim", "forde", "kyle", "orson"} & available(number))
            self.assertTrue({"ephraim", "forde", "kyle"} <= available("8"))
            for number in range(9, 15):
                self.assertNotIn(other_lord, available(str(number)))
                self.assertIn(campaign, available(str(number)))
            self.assertTrue({"eirika", "ephraim"} <= available("15"))
            self.assertNotIn("orson", available("f2"))
        self.assertIn("duessel", chapters["ephraim:10"].available_character_ids)
        self.assertNotIn("duessel", chapters["eirika:10"].available_character_ids)
        self.assertIn("innes", chapters["eirika:10"].available_character_ids)
        self.assertNotIn("innes", chapters["ephraim:10"].available_character_ids)
        self.assertIn("innes", chapters["ephraim:15"].available_character_ids)

    def test_support_bonuses(self):
        pair = next(pair for pair in FE8.supports if set(pair.character_ids) == {"eirika", "ephraim"})
        self.assertEqual(pair.affinities, ("light", "fire"))
        self.assertEqual(pair.bonus("C"), SupportBonus(1, 0, 5, 2, 5, 0))
        self.assertEqual(pair.bonus("B"), SupportBonus(2, 1, 10, 5, 10, 0))
        self.assertEqual(pair.bonus("A"), SupportBonus(3, 1, 15, 7, 15, 0))


class FE8DraftTests(unittest.TestCase):
    def test_both_story_routes_share_the_permanent_roster(self):
        first = draft(FE8, DraftOptions("eirika", 33, seed=1))
        second = draft(FE8, DraftOptions("ephraim", 33, seed=1))
        self.assertEqual(character_ids(first), character_ids(second))
        self.assertNotIn("orson", character_ids(first))
        self.assertEqual(len(first.supports), 83)
        self.assertEqual(len(second.supports), 83)
        self.assertEqual(first.free, ())
        self.assertEqual(first.routes, ())

    def test_single_lord_drafts(self):
        for campaign in ("eirika", "ephraim"):
            for chosen_lord, excluded_lord, companion in (("eirika", "ephraim", "forde"), ("ephraim", "eirika", "seth")):
                with self.subTest(campaign=campaign, lord=chosen_lord):
                    result = draft(FE8, DraftOptions(
                        campaign, 2, required_characters=(chosen_lord, companion),
                        excluded_characters=(excluded_lord,), seed=4,
                    ))
                    self.assertEqual(character_ids(result), {chosen_lord, companion})
                    self.assertTrue(all(coverage.covered for coverage in result.chapter_coverage if coverage.coverage_required))
                    self.assertEqual(len(result.chapter_coverage), 24)
        with self.assertRaisesRegex(ValueError, "covers"):
            draft(FE8, DraftOptions("eirika", 1, required_characters=("eirika",)))
        with self.assertRaisesRegex(ValueError, "covers"):
            draft(FE8, DraftOptions("ephraim", 1, required_characters=("ephraim",)))

    def test_required_free_lords_cover_maps_without_counting_slots(self):
        result = draft(FE8, DraftOptions("ephraim", 0, require_lords=True, lords_count_toward_size=False, seed=3))
        self.assertEqual(result.drafted, ())
        self.assertEqual({entry.id for entry in result.free}, {"eirika", "ephraim"})
        self.assertTrue(all(map_.covered for map_ in result.chapter_coverage if map_.coverage_required))
        self.assertEqual(len(result.supports), 1)

    def test_optional_postlude_and_unlocks(self):
        result = draft(FE8, DraftOptions("eirika", 4, include_postlude=True,
                                         required_characters=("seth", "forde", "orson", "lyon"), seed=5))
        self.assertTrue(result.include_postlude)
        self.assertEqual(result.team_size, 4)
        self.assertEqual(character_ids(result), {"seth", "forde", "orson", "lyon"})
        self.assertEqual({unlock.character_id for unlock in result.postlude_unlocks}, {"orson", "lyon"})
        self.assertEqual(len(result.chapter_coverage), 42)
        self.assertTrue(all(coverage.covered for coverage in result.chapter_coverage if coverage.coverage_required))
        for coverage in result.chapter_coverage:
            self.assertFalse({"orson", "lyon"} & set(coverage.usable_character_ids))
        guest_map = next(coverage for coverage in result.chapter_coverage if coverage.chapter.id == "eirika:5x")
        self.assertEqual(guest_map.chapter.free_guest_character_ids, ("orson",))
        self.assertEqual(guest_map.usable_character_ids, ("forde",))
        with self.assertRaisesRegex(ValueError, "covers"):
            draft(FE8, DraftOptions("eirika", 2, include_postlude=True, required_characters=("seth", "orson")))

    def test_standalone_creature_campaign_requires_a_starter(self):
        result = draft(FE8, DraftOptions("creature-campaign", 2, required_characters=("lyon",), seed=7))
        self.assertTrue(result.include_postlude)
        self.assertIn("lyon", character_ids(result))
        self.assertEqual(len(result.chapter_coverage), 18)
        self.assertTrue(all(coverage.covered for coverage in result.chapter_coverage if coverage.coverage_required))
        self.assertTrue(all("lyon" not in coverage.usable_character_ids for coverage in result.chapter_coverage))
        for coverage in (True, False):
            with self.assertRaisesRegex(ValueError, "postlude starter"):
                draft(FE8, DraftOptions("creature-campaign", 1, required_characters=("lyon",),
                                         require_chapter_coverage=coverage))
        full = draft(FE8, DraftOptions("creature-campaign", 43, seed=1))
        self.assertEqual(len(full.postlude_unlocks), 10)
        self.assertEqual(len(full.supports), 83)

    def test_coverage_can_be_disabled(self):
        result = draft(FE8, DraftOptions("eirika", 1, required_characters=("syrene",),
                                         require_chapter_coverage=False, seed=6))
        self.assertEqual(character_ids(result), {"syrene"})
        self.assertFalse(result.chapter_coverage[0].covered)
        self.assertTrue(result.chapter_coverage[-1].covered)
        with self.assertRaises(ValueError):
            draft(FE8, DraftOptions("eirika", 1, required_characters=("orson",),
                                    require_chapter_coverage=False))

    def test_seeded_drafts_are_reproducible_and_cover_all_maps(self):
        for campaign in ("eirika", "ephraim", "creature-campaign"):
            for seed in range(10):
                options = DraftOptions(campaign, 12, seed=seed)
                result = draft(FE8, options)
                self.assertEqual(result, draft(FE8, options))
                self.assertEqual(result.team_size, 12)
                self.assertTrue(all(coverage.covered for coverage in result.chapter_coverage if coverage.coverage_required))
