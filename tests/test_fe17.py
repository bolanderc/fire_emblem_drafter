import unittest
from collections import Counter
from dataclasses import replace

from fire_emblem_drafter import FE17, FE17Options, draft
from fire_emblem_drafter.games.fe17.classes import (CANON_PROMOTION, CLASSES_BY_ID, DLC_CLASSES, PERSONAL_CLASSES,
                                                   STOCK, learned_proficiencies)
from fire_emblem_drafter.games.fe17.game import DLC_UNITS, recruits_for, preparation_chapter


def options(size=12, **kwargs):
    return FE17Options("story", size, seed=42, **kwargs)


class EngageTests(unittest.TestCase):
    def test_catalog_and_default_story(self):
        self.assertEqual(len(FE17.characters), 41)
        self.assertEqual(len(FE17.classes), 76)
        self.assertEqual(len(FE17.supports), 462)
        result = draft(FE17, options(36))
        self.assertTrue(result.coverage_feasible)
        self.assertEqual(len([row for row in result.chapter_coverage if not row.chapter.optional]), 27)
        self.assertEqual(len(result.required_chapters), 2)
        self.assertEqual({e.id for e in result.drafted} & DLC_UNITS, set())
        self.assertTrue(all(not ring.character_id for ring in result.engage.emblems))
        for path in result.engage.class_paths:
            self.assertEqual(path.final_class_id, CANON_PROMOTION.get(path.character_id, path.recruitment_class_id))

    def test_ownership_balancing_and_free_lord(self):
        for size in (1, 5, 12, 15, 36):
            result = draft(FE17, options(size, randomize_emblems=True))
            counts = Counter(ring.character_id for ring in result.engage.emblems)
            self.assertEqual(len(result.engage.emblems), 12)
            self.assertTrue(set(counts) <= {entry.id for entry in result.drafted})
            distribution = [counts[entry.id] for entry in result.drafted]
            self.assertLessEqual(max(distribution) - min(distribution), 1)
        result = draft(FE17, options(0, require_lords=True, lords_count_toward_size=False, randomize_emblems=True))
        self.assertEqual({entry.id for entry in result.free}, {"alear"})
        self.assertEqual({ring.character_id for ring in result.engage.emblems}, {"alear"})
        self.assertEqual(result.team_size, 0)
        with self.assertRaisesRegex(ValueError, "at least one"):
            draft(FE17, options(0, require_chapter_coverage=False, randomize_emblems=True))

    def test_scripted_availability_and_training(self):
        result = draft(FE17, options(1, required_characters=("alear",), randomize_emblems=True))
        rings = {ring.emblem_id: ring for ring in result.engage.emblems}
        for ring in rings.values():
            self.assertNotIn(22, ring.usable_story_chapters)
            self.assertNotIn(11, ring.usable_story_chapters)
        self.assertEqual(rings["sigurd"].availability_windows, ((4, 10), (18, 21), (23, 26)))
        self.assertEqual(rings["marth"].availability_windows, ((4, 10), (23, 26)))
        self.assertEqual(rings["celica"].availability_windows, ((5, 10), (21, 21), (23, 26)))
        self.assertTrue(any(s.chapter == 11 and s.character_id == "ivy" and s.emblem_id == "lyn" for s in result.engage.scripted_pairings))
        self.assertTrue(any(s.chapter == 22 and s.character_id == "alear" for s in result.engage.scripted_pairings))
        self.assertEqual(result.engage.engage_plus_chapter, 23)
        recruit = recruits_for(options())
        celica = rings["celica"]
        early = learned_proficiencies(recruit["alear"], (celica,))
        self.assertEqual(early["tome"].first_training_chapter, 5)
        late = learned_proficiencies(recruit["kagetsu"], (replace(celica, character_id="kagetsu"),))
        self.assertEqual(late["tome"].first_training_chapter, 21)
        late = learned_proficiencies(recruit["veyle"], (replace(rings["leif"], character_id="veyle"),))
        self.assertEqual(late["axe"].first_training_chapter, 23)
        self.assertNotIn("axe", learned_proficiencies(recruit["veyle"], (rings["leif"],)))

    def test_joining_map_and_paralogues(self):
        result = draft(FE17, options(36))
        chapters = {row.chapter.id: row for row in result.chapter_coverage}
        self.assertEqual(chapters["story:0"].usable_character_ids, ("alear",))
        self.assertIn("vander", chapters["story:1"].usable_character_ids)
        self.assertNotIn("hortensia", chapters["story:14"].usable_character_ids)
        self.assertIn("hortensia", chapters["story:15"].usable_character_ids)
        self.assertIn("seadall", chapters["story:15"].usable_character_ids)
        self.assertIn("ivy", chapters["story:11"].usable_character_ids)
        self.assertIn("veyle", chapters["story:22"].usable_character_ids)
        self.assertIn("jean", chapters["story:paralogue:budding-talent"].usable_character_ids)
        self.assertIn("anna", chapters["story:paralogue:mysterious-merchant"].usable_character_ids)
        self.assertEqual({row.chapter.id for row in result.chapter_coverage if row.chapter.optional and row.coverage_required},
                         {"story:paralogue:budding-talent", "story:paralogue:mysterious-merchant"})
        without_alear = draft(FE17, options(5, excluded_characters=("alear",)))
        self.assertTrue(without_alear.coverage_feasible)
        self.assertEqual(next(row for row in without_alear.chapter_coverage if row.chapter.id == "story:0").scripted_free_character_ids, ("alear",))
        result = draft(FE17, options(1, excluded_characters=("alear",), require_chapter_coverage=False,
                                     required_characters=("seadall",)))
        self.assertFalse(result.coverage_feasible)
        self.assertIn("seadall", {entry.id for entry in result.drafted})

    def test_dlc_independence_and_late_recruitment(self):
        for unit in DLC_UNITS:
            with self.assertRaises(ValueError):
                draft(FE17, options(required_characters=(unit,)))
        result = draft(FE17, options(41, include_xenologue_recruits=True, xenologue_cleared_after_chapter=12))
        self.assertEqual(len(result.engage.emblems), 12)
        recruits = {row.character_id: row for row in result.engage.recruitments}
        for unit in DLC_UNITS:
            self.assertEqual(recruits[unit].first_story_chapter, 13)
        self.assertFalse(any(path.final_class_id in DLC_CLASSES for path in result.engage.class_paths))
        result = draft(FE17, options(8, include_dlc_emblems=True, randomize_emblems=True))
        self.assertEqual(len(result.engage.emblems), 19)
        self.assertEqual(len([row for row in result.engage.unlocks if row.required and not row.unavailable_emblem_id
                              and "Obtain" in row.requirement]), 6)
        self.assertFalse(DLC_UNITS & {entry.id for entry in result.drafted})
        result = draft(FE17, options(36, include_xenologue_classes=True, randomize_classes=True))
        self.assertTrue(any(path.final_class_id in DLC_CLASSES for path in result.engage.class_paths))
        self.assertFalse(DLC_UNITS & {entry.id for entry in result.drafted})

    def test_class_feasibility_and_seal_inventory(self):
        for seed in range(10):
            opts = replace(options(41, randomize_classes=True, include_dlc_emblems=True, include_xenologue_recruits=True,
                                   include_xenologue_classes=True), seed=seed)
            result = draft(FE17, opts)
            self.assertEqual(len(result.engage.emblems), 19)
            rings = {ring.emblem_id: ring for ring in result.engage.emblems}
            recruits = recruits_for(opts)
            counts = Counter()
            for path in result.engage.class_paths:
                owner = path.character_id
                self.assertIn(path.final_class_id, CLASSES_BY_ID)
                if path.final_class_id in PERSONAL_CLASSES:
                    self.assertEqual(PERSONAL_CLASSES[path.final_class_id], owner)
                learned = {row.weapon_type: row for row in path.learned_proficiencies}
                self.assertTrue(all(rings[row.emblem_id].character_id == owner for row in learned.values()))
                start = path.recruitment_class_id
                previous = preparation_chapter(recruits[owner])
                for step in path.steps:
                    self.assertGreaterEqual(step.earliest_chapter, previous)
                    self.assertNotIn(step.earliest_chapter, (11, 22))
                    self.assertLessEqual(step.earliest_chapter, 26)
                    for weapon in step.proficiencies:
                        if weapon not in path.initial_proficiencies:
                            self.assertLessEqual(learned[weapon].first_training_chapter, step.earliest_chapter)
                    if step.seal == "Master Seal":
                        self.assertIn(step.class_id, CLASSES_BY_ID[start][5])
                        self.assertEqual(step.minimum_level, 10)
                    elif step.seal == "Second Seal" and CLASSES_BY_ID[start][2] == "special" and CLASSES_BY_ID[step.class_id][2] == "advanced":
                        self.assertEqual(step.minimum_level, 21)
                    counts[(step.seal, step.earliest_chapter)] += 1
                    previous, start = step.earliest_chapter, step.class_id
                self.assertEqual(start, path.final_class_id)
            for seal, stock in STOCK.items():
                for n in range(7, 18):
                    budget = sum(amount for ch, amount in stock.items() if ch <= n) + 1 + (seal == "Master Seal")
                    self.assertLessEqual(sum(amount for (item, ch), amount in counts.items() if item == seal and ch <= n), budget)

    def test_supports_and_pact_ring(self):
        result = draft(FE17, options(2, required_characters=("alear", "vander")))
        first = next(row for row in result.supports if row.character_ids == ("alear", "vander"))
        second = next(row for row in result.supports if row.character_ids == ("vander", "alear"))
        self.assertEqual(first.point_requirements, (5, 15, 25))
        self.assertEqual(first.bonus("S").critical, 6)
        self.assertEqual(second.bonus("S").avoid, 20)
        self.assertEqual(result.engage.pact_ring_character_ids, ("vander",))
        self.assertFalse(next(row.required for row in result.engage.unlocks if row.chapter_id.endswith("the-connector")))

    def test_invalid_options(self):
        for opts in (options(route_choices={"route": "choice"}),
                     options(xenologue_cleared_after_chapter=True),
                     options(xenologue_cleared_after_chapter=5),
                     options(xenologue_cleared_after_chapter=26),
                     options(include_xenologue_classes=True, xenologue_cleared_after_chapter=10),
                     options(include_xenologue_recruits=True, xenologue_cleared_after_chapter=21),
                     options(required_characters=("alear",), excluded_characters=("alear",)),
                     options(37)):
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                draft(FE17, opts)
