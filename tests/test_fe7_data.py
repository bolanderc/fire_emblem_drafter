import unittest
from collections import Counter

from fire_emblem_drafter import FE7
from fire_emblem_drafter.games.fe7.supports import AFFINITY_BONUSES, support_bonus
from fire_emblem_drafter.models import SupportBonus


class FE7DataTests(unittest.TestCase):
    def test_complete_roster_and_support_pairs(self):
        self.assertEqual(len(FE7.characters), 44)
        self.assertEqual(len(FE7.supports), 115)
        counts = Counter(chapter.campaign for chapter in FE7.chapters)
        self.assertEqual(counts, {"lyn": 12, "eliwood": 30, "hector": 34})
        support_pairs = {frozenset(support.character_ids) for support in FE7.supports}
        self.assertEqual(len(support_pairs), 115)
        for character in FE7.characters:
            self.assertIn(character.affinity, AFFINITY_BONUSES)
            expected = {
                next(iter(pair - {character.id}))
                for pair in support_pairs if character.id in pair
            }
            self.assertEqual(set(character.support_partner_ids), expected)

    def test_recruitment_references_and_campaigns(self):
        roster = {character.id: character for character in FE7.characters}
        chapters = {chapter.id: chapter for chapter in FE7.chapters}
        self.assertEqual(roster["lyn"].recruitment_chapter_ids, ("lyn:p", "eliwood:15", "hector:16"))
        self.assertEqual(roster["farina"].recruitment_chapter_ids, ("hector:25",))
        self.assertEqual(roster["karla"].recruitment_chapter_ids, ("hector:31x",))
        self.assertEqual(chapters["eliwood:23:linus"].route_choice_id, "linus")
        self.assertEqual(chapters["hector:24:lloyd"].route_choice_id, "lloyd")
        self.assertTrue(chapters["eliwood:16x"].optional)
        self.assertFalse(chapters["hector:31x"].optional)
        self.assertEqual(roster["nils"].support_partner_ids, ())
        self.assertEqual(set(roster["ninian"].support_partner_ids), {"eliwood", "florina", "hawkeye"})
        self.assertTrue(roster["merlinus"].free)

    def test_support_bonuses_round_after_combining_and_scaling(self):
        self.assertEqual(support_bonus("fire", "anima", "C"), SupportBonus(1, 0, 2, 5, 2, 2))
        self.assertEqual(support_bonus("fire", "anima", "B"), SupportBonus(2, 1, 5, 10, 5, 5))
        self.assertEqual(support_bonus("fire", "anima", "A"), SupportBonus(3, 1, 7, 15, 7, 7))
        self.assertEqual(support_bonus("thunder", "light", "A"), SupportBonus(1, 3, 7, 7, 15, 7))
        self.assertEqual(support_bonus("light", "thunder", "a"), SupportBonus(1, 3, 7, 7, 15, 7))
        with self.assertRaisesRegex(ValueError, "rank"):
            support_bonus("fire", "ice", "S")
        with self.assertRaisesRegex(ValueError, "affinity"):
            support_bonus("earth", "ice", "C")

    def test_pent_and_louise_start_supported(self):
        support = next(pair for pair in FE7.supports if set(pair.character_ids) == {"pent", "louise"})
        self.assertEqual(support.starting_rank, "A")
        self.assertEqual(support.bonus("A"), support_bonus("ice", "light", "A"))
