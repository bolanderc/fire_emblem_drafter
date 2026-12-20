import itertools
import unittest

from fire_emblem_drafter import DraftOptions, FE7, draft


def character_ids(result):
    return {character.id for character in result.characters}


class DraftTests(unittest.TestCase):
    def test_lyn_campaign(self):
        result = draft(FE7, DraftOptions("lyn", 13, require_lords=True, seed=5))
        self.assertEqual(result.team_size, 13)
        self.assertEqual(character_ids(result), {
            "lyn", "sain", "kent", "florina", "wil", "dorcas", "serra", "erk", "rath",
            "matthew", "nils", "lucius", "wallace",
        })
        self.assertEqual(result.free, ())
        self.assertEqual(result.supports, ())
        self.assertEqual(result.routes, ())

    def test_main_campaign_rosters_and_linked_slot(self):
        for campaign, size in (("eliwood", 38), ("hector", 40)):
            for prelude in (False, True):
                with self.subTest(campaign=campaign, prelude=prelude):
                    result = draft(FE7, DraftOptions(campaign, size, include_lyn=prelude, seed=5))
                    ids = character_ids(result)
                    self.assertEqual(result.team_size, size)
                    self.assertEqual(len(result.characters), size + 2)
                    self.assertEqual([entry.id for entry in result.free], ["merlinus"])
                    linked = next(entry for entry in result.drafted if entry.id == "ninian-nils")
                    self.assertEqual({character.id for character in linked.characters}, {"ninian", "nils"})
                    self.assertEqual({"farina", "karla"} <= ids, campaign == "hector")
                    self.assertEqual(len(ids & {"wallace", "geitz"}), 1)
                    self.assertEqual(len(ids & {"karel", "harken"}), 1)

    def test_lords_count_toward_size(self):
        result = draft(FE7, DraftOptions("hector", 3, require_lords=True, seed=1))
        self.assertEqual({entry.id for entry in result.drafted}, {"lyn", "eliwood", "hector"})
        self.assertEqual([entry.id for entry in result.free], ["merlinus"])
        self.assertEqual(len(result.supports), 3)

    def test_free_required_lords(self):
        result = draft(FE7, DraftOptions("eliwood", 2, require_lords=True, lords_count_toward_size=False, seed=1))
        self.assertEqual(result.team_size, 2)
        self.assertEqual({entry.id for entry in result.free}, {"lyn", "eliwood", "hector", "merlinus"})
        self.assertEqual(len(result.characters), 6 + ("nils" in character_ids(result)))
        self.assertTrue(frozenset({"lyn", "eliwood"}) in {
            frozenset(support.character_ids) for support in result.supports
        })

    def test_route_restrictions_for_every_main_campaign_combination(self):
        for campaign, prelude, first, second, recruit in itertools.product(
            ("eliwood", "hector"), (False, True), ("linus", "lloyd"),
            ("kenneth", "jerme"), ("karel", "harken"),
        ):
            with self.subTest(campaign=campaign, prelude=prelude, routes=(first, second, recruit)):
                result = draft(FE7, DraftOptions(
                    campaign, 15, include_lyn=prelude, require_lords=True,
                    required_characters=("geitz" if first == "linus" else "wallace", recruit),
                    route_choices={
                        "four-fanged-offense": first,
                        "pale-flower-of-darkness": second,
                        "pale-flower-recruit": recruit,
                    }, seed=34,
                ))
                ids = character_ids(result)
                self.assertEqual(result.team_size, 15)
                self.assertEqual(len(ids & {"wallace", "geitz"}), 1)
                self.assertEqual(len(ids & {"karel", "harken"}), 1)
                self.assertEqual([route.compatible_choices[0].id for route in result.routes], [first, second, recruit])
                self.assertTrue(all(route.required for route in result.routes))

    def test_report_only_restricts_routes_when_needed(self):
        unrestricted = draft(FE7, DraftOptions("eliwood", 1, required_characters=("eliwood",), seed=2))
        self.assertTrue(all(len(route.compatible_choices) == 2 for route in unrestricted.routes))
        restricted = draft(FE7, DraftOptions("hector", 2, required_characters=("geitz", "harken"), seed=2,
                                             require_chapter_coverage=False))
        self.assertEqual([[choice.id for choice in route.compatible_choices] for route in restricted.routes],
                         [["linus"], ["kenneth", "jerme"], ["harken"]])

    def test_support_pool_includes_all_selected_pairs(self):
        result = draft(FE7, DraftOptions("hector", 6, required_characters=(
            "ninian", "eliwood", "florina", "hawkeye", "marcus", "pent",
        ), seed=1, require_chapter_coverage=False))
        ids = character_ids(result) - {"merlinus"}
        expected = {support.character_ids for support in FE7.supports if set(support.character_ids) <= ids}
        actual = {support.character_ids for support in result.supports}
        self.assertEqual(actual, expected)
        self.assertTrue(any("ninian" in pair for pair in actual))
        self.assertFalse(any("nils" in pair or "merlinus" in pair for pair in actual))

    def test_required_gaiden_chapter(self):
        result = draft(FE7, DraftOptions("eliwood", 1, required_characters=("canas",), seed=1,
                                         require_chapter_coverage=False))
        self.assertEqual([chapter.id for chapter in result.required_chapters], ["eliwood:16x"])

    def test_reproducibility_and_random_variation(self):
        options = DraftOptions("hector", 12, seed=7)
        self.assertEqual(draft(FE7, options), draft(FE7, options))
        teams = {
            tuple(entry.id for entry in draft(FE7, DraftOptions("hector", 12, seed=seed)).drafted)
            for seed in range(20)
        }
        self.assertGreater(len(teams), 1)

    def test_exclusions_and_linked_characters(self):
        result = draft(FE7, DraftOptions("hector", 2, required_characters=("ninian", "nils", "karla"), seed=2,
                                         require_chapter_coverage=False))
        self.assertEqual({entry.id for entry in result.drafted}, {"ninian-nils", "karla"})
        result = draft(FE7, DraftOptions("eliwood", 10, excluded_characters=("nils", "marcus"), seed=2))
        self.assertFalse(character_ids(result) & {"ninian", "nils", "marcus"})

    def test_impossible_options(self):
        cases = (
            DraftOptions("unknown", 10), DraftOptions("lyn", -1), DraftOptions("lyn", True),
            DraftOptions("lyn", 1.5), DraftOptions("lyn", 14), DraftOptions("lyn", 1, include_lyn=True),
            DraftOptions("hector", 2, require_lords=True),
            DraftOptions("eliwood", 39), DraftOptions("hector", 41),
            DraftOptions("eliwood", 1, required_characters=("karla",)),
            DraftOptions("lyn", 1, required_characters=("ninian",)),
            DraftOptions("hector", 2, required_characters=("wallace", "geitz"), include_lyn=True),
            DraftOptions("eliwood", 2, required_characters=("karel", "harken")),
            DraftOptions("hector", 1, required_characters=("wallace",), route_choices={"four-fanged-offense": "linus"}),
            DraftOptions("lyn", 1, route_choices={"four-fanged-offense": "linus"}),
            DraftOptions("hector", 1, route_choices={"four-fanged-offense": "unknown"}),
            DraftOptions("hector", 1, required_characters=("unknown",)),
            DraftOptions("hector", 1, required_characters=("nils",), excluded_characters=("ninian",)),
            DraftOptions("hector", 1, excluded_characters=("merlinus",)),
        )
        for options in cases:
            with self.subTest(options=options), self.assertRaises(ValueError):
                draft(FE7, options)
