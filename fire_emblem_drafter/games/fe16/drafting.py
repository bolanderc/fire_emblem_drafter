"""Route-aware roster selection, optional random campaign and certifications."""

import random
from dataclasses import replace

from ...drafting.coverage import covering_slots
from ...drafting.contract import map_required
from ...drafting.engine import _slot_ids
from ...drafting.result import ChapterCoverage, DraftEntry, DraftResult, RouteResult, ThreeHousesDetails, ThreeHousesParalogue
from .classes import class_path
from .data import (CF, SS, AM, VW, CINDERED, STORY_CAMPAIGNS, HOUSE_BY_UNIT, HOUSE_LEADERS, WOLVES,
                   REQUIRED_LORDS, PARALOGUES, UNIT_IDS)
from .game import BLACK_EAGLES, paralogue_chapter, story_chapters
from .recruitment import available, enabled_recruits
from .supports import drafted_supports


def _validate(options, game):
    if options.avatar_gender not in ("random", "male", "female"):
        raise ValueError("avatar_gender must be random, male or female")
    if type(options.cindered_shadows_cleared_chapters) is not int or not 0 <= options.cindered_shadows_cleared_chapters <= 7:
        raise ValueError("Cindered Shadows progress must be from 0 to 7")
    if options.campaign_pool is not None:
        if options.campaign != "random":
            raise ValueError("campaign_pool requires campaign='random'")
        if (not isinstance(options.campaign_pool, tuple) or not options.campaign_pool
                or not set(options.campaign_pool) <= set(game.campaigns)):
            raise ValueError("campaign_pool must contain supported Three Houses campaigns")
    if set(options.route_choices) - {BLACK_EAGLES.id}:
        raise ValueError("Unknown Three Houses route restriction")
    if BLACK_EAGLES.id in options.route_choices and options.route_choices[BLACK_EAGLES.id] not in (CF, SS):
        raise ValueError("Unknown Black Eagles route choice")


def _dancer_eligible(unit, recruits):
    return (unit in HOUSE_BY_UNIT or unit in WOLVES or unit == "flayn") and recruits[unit].earliest_chapter <= 9


def _paralogues(campaign, selected, recruits):
    if campaign == CINDERED:
        return (), (), ()
    details, required_chapters, optional_chapters = [], [], []
    # Flayn is temporarily recruited in the academy even in Crimson Flower.
    # Undrafted focus units can meet optional recruitment prerequisites.
    for slug, name, routes, earliest, latest, focus, either, prerequisite in PARALOGUES:
        if campaign not in routes:
            continue
        possible = {unit for unit in focus if unit in recruits and any(available(unit, recruits[unit], campaign, n)
                    for n in range(earliest, latest + 1))}
        if slug == "an-ocean-view" and campaign == CF:
            possible.add("flayn")
        if focus and (not possible if either else not set(focus) <= possible):
            continue
        if either:
            earliest = max(earliest, min(recruits[unit].earliest_chapter for unit in possible))
        elif focus and not (slug == "an-ocean-view" and campaign == CF):
            earliest = max(earliest, max(recruits[unit].earliest_chapter for unit in focus))
        recruited = set(focus) & (selected | {"byleth"})
        unlocked = bool(recruited) if either else set(focus) <= recruited
        if slug == "an-ocean-view":
            unlocked = True  # Flayn joins automatically during Part I on every route.
        additional = () if unlocked else tuple(unit for unit in focus if unit not in recruited and unit in possible)
        required = slug == "war-for-the-weak" and "dedue" in selected
        chapter = paralogue_chapter(campaign, slug, name, earliest, latest, recruits)
        details.append(ThreeHousesParalogue(chapter.id, earliest, latest, focus, either, required, prerequisite, unlocked, additional))
        optional_chapters.append(chapter)
        if required:
            required_chapters.append(chapter)
    return tuple(details), tuple(required_chapters), tuple(optional_chapters)


def _draft_campaign(game, options, required, excluded, gender, explicit_required):
    campaign = options.campaign
    if campaign == CINDERED and (options.randomize_dancer or options.dancer_character_id or options.include_ashen_wolves
                                 or options.include_dlc_classes or options.include_dlc_anna):
        raise ValueError("Main-campaign DLC options and Dancer are unavailable in Cindered Shadows")
    if options.route_choices and (campaign not in BLACK_EAGLES.campaigns or options.route_choices[BLACK_EAGLES.id] != campaign):
        raise ValueError("Requested Black Eagles route is incompatible with the campaign")
    recruits = enabled_recruits(campaign, gender, options, UNIT_IDS)
    candidates = set(recruits) - excluded
    required = set(required)
    lords = set(REQUIRED_LORDS[campaign])
    if options.require_lords:
        required.update(lords)
    if options.dancer_character_id is not None:
        dancer = options.dancer_character_id
        if dancer not in candidates or not _dancer_eligible(dancer, recruits):
            raise ValueError("Requested Dancer cannot enter the White Heron Cup")
        required.add(dancer)
    else:
        dancer = ""
    free = (required if options.require_lords else _slot_ids(game, explicit_required)) & lords if not options.lords_count_toward_size else set()
    if not required <= candidates or len(required - free) > options.team_size or options.team_size > len(candidates - free):
        raise ValueError("No legal team satisfies the size and recruitment requirements")
    rng = random.Random(options.seed)
    chapters = story_chapters(campaign, recruits)
    requirements = [set(chapter.available_character_ids) & candidates for chapter in chapters
                    if map_required("fe16", chapter, options)] if options.require_chapter_coverage else []
    budget = options.team_size - len(required - free)
    covered = covering_slots(requirements, required, budget, rng)
    if covered is None:
        raise ValueError("No legal team covers every required map")
    selected = required | covered | set(rng.sample(sorted(candidates - required - covered), budget - len(covered)))
    if options.randomize_dancer and not dancer:
        eligible_dancers = sorted(unit for unit in selected if _dancer_eligible(unit, recruits))
        if eligible_dancers:
            dancer = rng.choice(eligible_dancers)
    drafted, free_entries, recruitments, assignments, class_paths = [], [], [], [], []
    for character in game.characters:
        unit = character.id
        if unit not in selected:
            continue
        recruit = recruits[unit]
        if unit == dancer and recruit.latest_chapter > 9:
            recruit = replace(recruit, latest_chapter=9, requirements=recruit.requirements + ("Recruit before the Chapter 9 White Heron Cup (December 16)",),
                              thresholds=tuple(replace(t, latest_chapter=min(9, t.latest_chapter)) for t in recruit.thresholds if t.earliest_chapter <= 9),
                              recruitment_classes=tuple((start, min(9, end), cls) for start, end, cls in recruit.recruitment_classes if start <= 9),
                              alternate_chapter=None)
            recruits[unit] = recruit
        recruitments.append(recruit)
        chosen = replace(character, recruitment_chapter_ids=(f"{campaign}:{recruit.earliest_chapter}",),
                         is_lord=unit in lords, recruitment_requirement="; ".join(recruit.requirements))
        (free_entries if unit in free else drafted).append(DraftEntry(unit, (chosen,)))
        assignment, path = class_path(unit, gender, options, rng, dancer, recruit.recruitment_classes[0][2])
        assignments.append(assignment)
        class_paths.append(path)
    paralogues, required_chapters, optional_chapters = _paralogues(campaign, selected, recruits)
    coverage = tuple(ChapterCoverage(chapter, tuple(sorted(selected & set(chapter.available_character_ids))))
                     for chapter in chapters + optional_chapters)
    supports, s_partners = drafted_supports(game, campaign, selected, recruits, gender)
    routes, route_requirements = (), ()
    if campaign in BLACK_EAGLES.campaigns:
        choice = next(choice for choice in BLACK_EAGLES.choices if choice.id == campaign)
        routes = (RouteResult(BLACK_EAGLES.id, BLACK_EAGLES.name, (choice,)),)
        route_requirements = (choice.requirement,)
    details = ThreeHousesDetails(gender, tuple(recruitments), tuple(class_paths), paralogues, s_partners, dancer, route_requirements)
    return DraftResult(game.id, campaign, False, tuple(drafted), tuple(free_entries), supports, routes, required_chapters,
                       coverage, coverage_feasible=all(item.covered for item in coverage if map_required("fe16", item.chapter, options, {c.id for c in required_chapters})), class_assignments=tuple(assignments),
                       three_houses=details)


def draft_three_houses(game, options, explicit_required=()):
    _validate(options, game)
    required = _slot_ids(game, options.required_characters)
    excluded = _slot_ids(game, options.excluded_characters)
    if required & excluded:
        raise ValueError("A character cannot be both required and excluded")
    if options.dancer_character_id is not None:
        _slot_ids(game, (options.dancer_character_id,))
    # Use the same avatar draw for explicit and randomly selected campaigns.
    rng = random.Random(options.seed)
    gender = rng.choice(("male", "female")) if options.avatar_gender == "random" else options.avatar_gender
    if options.campaign != "random":
        return _draft_campaign(game, options, required, excluded, gender, explicit_required)
    pool = sorted(set(options.campaign_pool or STORY_CAMPAIGNS))
    rng.shuffle(pool)
    failures = []
    for campaign in pool:
        try:
            return _draft_campaign(game, replace(options, campaign=campaign, campaign_pool=None), required, excluded, gender, explicit_required)
        except ValueError as error:
            failures.append(f"{campaign}: {error}")
    raise ValueError("No compatible Three Houses campaign: " + "; ".join(failures))
