"""Build a seeded roster, permanent Emblem assignments and legal class paths."""

import random
from dataclasses import replace

from ...drafting.coverage import covering_slots
from ...drafting.contract import map_required
from ...drafting.engine import _slot_ids
from ...drafting.result import (ChapterCoverage, ClassAssignment, DraftEntry, DraftResult,
                                EngageDetails, EngageUnlock)
from .classes import class_path, schedule_seals
from .data import PARALOGUES
from .emblems import assign_emblems, emblem_catalog, DIVINE_PARALOGUES, SCRIPTED_PAIRINGS
from .game import recruits_for, story_chapters, paralogue_chapter, paralogue_id


def _unlocks(recruits, selected, emblems, paths, options):
    required = {recruits[unit].join_chapter_id for unit in selected if "paralogue:" in recruits[unit].join_chapter_id}
    if any(emblem.character_id for emblem in emblems):
        required.update(row.acquisition_paralogue_id for row in emblems if row.character_id and row.acquisition_paralogue_id)
    for path in paths:
        for proficiency in path.learned_proficiencies:
            if proficiency.bond_level > 10:
                ring = next(row for row in emblems if row.emblem_id == proficiency.emblem_id)
                if ring.bond_cap_paralogue_id:
                    required.add(ring.bond_cap_paralogue_id)
    para_rows = PARALOGUES + (DIVINE_PARALOGUES if options.include_dlc_emblems else ())
    unlocks, required_chapters, optional_chapters = [], [], []
    for slug, name, first, emblem in para_rows:
        cid = paralogue_id(slug)
        if slug in ("budding-talent", "mysterious-merchant"):
            reward = "Recruit Jean" if slug == "budding-talent" else "Recruit Anna"
        elif slug == "the-connector":
            reward = "Obtain the Pact Ring"
        elif (slug, name, first, emblem) in DIVINE_PARALOGUES:
            reward = f"Obtain {emblem.capitalize()} bracelet"
            if emblem != "tiki":
                reward += "; complete The Ancestor first"
        else:
            reward = f"Raise {emblem.capitalize()}'s bond cap to 20"
        unavailable = emblem if (slug, name, first, emblem) in PARALOGUES else ""
        unlocks.append(EngageUnlock(cid, first, reward, cid in required, unavailable))
        chapter = paralogue_chapter(slug, name, first, recruits)
        optional_chapters.append(chapter)
        if cid in required:
            required_chapters.append(chapter)
    return tuple(unlocks), tuple(required_chapters), tuple(optional_chapters)


def draft_engage(game, options, explicit_required=()):
    if options.route_choices:
        raise ValueError("Engage has no route restrictions")
    if type(options.xenologue_cleared_after_chapter) is not int or not 6 <= options.xenologue_cleared_after_chapter <= 25:
        raise ValueError("Fell Xenologue clear must be after Chapter 6 through Chapter 25")
    if (options.include_xenologue_recruits or options.include_xenologue_classes) and options.xenologue_cleared_after_chapter in (10, 21):
        raise ValueError("Fell Xenologue cannot be cleared between consecutive story battles")
    recruits = recruits_for(options)
    required = _slot_ids(game, options.required_characters)
    excluded = _slot_ids(game, options.excluded_characters)
    if options.require_lords:
        required.add("alear")
    free = {"alear"} & (required if options.require_lords else _slot_ids(game, explicit_required)) if not options.lords_count_toward_size else set()
    candidates = set(recruits) - excluded
    if not required <= candidates or len(required - free) > options.team_size or options.team_size > len(candidates - free):
        raise ValueError("No legal Engage team satisfies the size and recruitment requirements")
    rng = random.Random(options.seed)
    chapters = story_chapters(recruits)
    requirements = [set(chapter.available_character_ids) & candidates for chapter in chapters
                    if map_required("fe17", chapter, options)] if options.require_chapter_coverage else []
    budget = options.team_size - len(required - free)
    covered = covering_slots(requirements, required, budget, rng)
    if covered is None:
        raise ValueError("No legal Engage team covers every required story map")
    selected = required | covered | set(rng.sample(sorted(candidates - required - covered), budget - len(covered)))
    emblems = emblem_catalog(options.include_dlc_emblems)
    if options.randomize_emblems or options.randomize_classes:
        emblems = assign_emblems(emblems, selected, recruits, rng)
    paths = schedule_seals(tuple(class_path(recruits[unit], options, emblems, rng, "anna" in selected) for unit in sorted(selected)),
                           options, "anna" in selected)
    unlocks, required_chapters, optional_chapters = _unlocks(recruits, selected, emblems, paths, options)
    coverage = tuple(ChapterCoverage(chapter, tuple(sorted(selected & set(chapter.available_character_ids))))
                     for chapter in chapters + optional_chapters)
    entries = tuple(DraftEntry(character.id, (replace(character, recruitment_chapter_ids=(recruits[character.id].join_chapter_id,),
                         recruitment_requirement=recruits[character.id].requirement),))
                    for character in game.characters if character.id in selected)
    supports = tuple(support for support in game.supports if set(support.character_ids) <= selected)
    pact = tuple(sorted(selected - {"alear"}))
    class_assignments = tuple(ClassAssignment(path.character_id, path.recruitment_class_id, path.final_class_id,
                             earliest_reclass_chapter_id=f"story:{path.steps[0].earliest_chapter}" if path.steps else "",
                             intermediate_class_ids=tuple(step.class_id for step in path.steps[:-1])) for path in paths)
    details = EngageDetails(tuple(recruits[unit] for unit in sorted(selected)), emblems, SCRIPTED_PAIRINGS, paths,
                            unlocks, pact, xenologue_cleared_after_chapter=options.xenologue_cleared_after_chapter
                            if options.include_xenologue_recruits or options.include_xenologue_classes else None)
    return DraftResult(game.id, options.campaign, False,
                       tuple(entry for entry in entries if entry.id not in free),
                       tuple(entry for entry in entries if entry.id in free), supports, (), required_chapters, coverage,
                       class_assignments=class_assignments, coverage_feasible=all(row.covered for row in coverage if map_required("fe17", row.chapter, options, {c.id for c in required_chapters})),
                       engage=details)
