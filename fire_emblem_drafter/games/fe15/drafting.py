"""Solve compatible army assignments, exact quotas and the postgame party."""

import itertools
import random
from dataclasses import replace

from ...drafting.coverage import covering_slots
from ...drafting.contract import map_required
from ...drafting.engine import _slot_ids
from ...drafting.result import ArmyAssignment, ChapterCoverage, DraftEntry, DraftResult, RouteResult, ValentiaDetails
from .classes import assign_classes
from .data import FLEXIBLE, LORDS, RECRUITMENT_MAPS
from .game import DEFAULT_ARMIES, chapters
from .supports import drafted_supports


def _validate_options(options):
    for name, value, minimum, maximum in (
        ("alm_team_size", options.alm_team_size, 0, options.team_size),
        ("celica_team_size", options.celica_team_size, 0, options.team_size),
        ("thabes_size", options.thabes_size, 1, 10),
        ("pitchfork_count", options.pitchfork_count, 0, 3),
    ):
        if value is None and name != "pitchfork_count":
            continue
        if type(value) is not int or not minimum <= value <= maximum:
            raise ValueError(f"{name} must be an integer from {minimum} to {maximum}")
    alm, celica = options.alm_team_size, options.celica_team_size
    if options.campaign == "act6" and (alm is not None or celica is not None or options.include_postlude):
        raise ValueError("Army quotas and include_postlude apply only to story drafts")
    if options.thabes_size is not None and options.campaign != "act6" and not options.include_postlude:
        raise ValueError("A Thabes subset requires Act 6")
    if alm is not None and celica is not None and alm + celica != options.team_size:
        raise ValueError("Army sizes must sum to the requested team size")
    if alm is None and celica is None:
        return None
    if alm is None:
        alm = options.team_size - celica
    return {"alm": alm, "celica": options.team_size - alm}


def _scenarios(game, options, eligible):
    restrictions = game.route_restrictions
    if set(options.route_choices) - {route.id for route in restrictions}:
        raise ValueError("Unknown route restriction")
    alternatives = []
    for route in restrictions:
        requested = options.route_choices.get(route.id)
        choices = [choice for choice in route.choices if requested is None or choice.id == requested]
        if not choices:
            raise ValueError(f"Unknown route choice for {route.id}: {requested}")
        alternatives.append(choices)
    for choices in itertools.product(*alternatives):
        desert = choices[0].id
        armies = dict(DEFAULT_ARMIES)
        for unit, choice in zip(FLEXIBLE, choices[1:]):
            armies[unit] = choice.id.split("-")[1]
        candidates = eligible - set(choices[0].excluded_character_ids)
        available_chapters = chapters(armies, candidates)
        opposite = "3:southern-desert" if desert == "recruit-sonya" else "3:northern-desert"
        active = tuple(chapter for chapter in available_chapters if chapter.id != opposite and (
            chapter.campaign == options.campaign or options.include_postlude
        ) and (not chapter.id.startswith("dlc:") or options.include_dlc_supports))
        yield choices, armies, candidates, active


def _requirements(active, candidates, options):
    requirements = [set(chapter.available_character_ids) for chapter in active
                    if map_required("fe15", chapter, options) and options.require_chapter_coverage]
    if options.thabes_size is not None or (options.require_chapter_coverage and any(
            chapter.id == "6:thabes" for chapter in active)):
        requirements.append(LORDS & candidates)
    return requirements


def _fill(candidates, required, free, requirements, size, rng):
    budget = size - len(required - free)
    if budget < 0 or len(candidates - free) < size or not required <= candidates:
        return None
    coverage = covering_slots((units & candidates for units in requirements), required, budget, rng)
    if coverage is None:
        return None
    return required | coverage | set(rng.sample(sorted(candidates - required - coverage), budget - len(coverage)))


def _solve(candidates, required, free, requirements, quotas, armies, size, rng):
    if not required <= candidates:
        return None
    if quotas is None:
        return _fill(candidates, required, free, requirements, size, rng)
    # In a story draft with coverage disabled, requesting Thabes can still
    # impose a cross-army lord requirement. Try either legal leader before
    # solving the independent quotas.
    if LORDS & candidates in requirements and not required & LORDS:
        leaders = sorted(LORDS & candidates)
        rng.shuffle(leaders)
        for leader in leaders:
            selected = _solve(candidates, required | {leader}, free, requirements, quotas, armies, size, rng)
            if selected is not None:
                return selected
        return None
    selected = set()
    for army, quota in quotas.items():
        pool = {unit for unit in candidates if armies[unit] == army}
        # Every story map before the reunion belongs to exactly one army.
        # The final map and postgame are covered by the selected story units.
        local = [units for units in requirements if units <= pool]
        members = _fill(pool, required & pool, free & pool, local, quota, rng)
        if members is None:
            return None
        selected.update(members)
    return selected if all(selected & units for units in requirements) else None


def _route_results(game, scenarios, selected, armies, options):
    compatible = [choices for choices, candidate_armies, eligible, active in scenarios
                  if selected <= eligible and all(candidate_armies[unit] == armies[unit] for unit in selected)
                  and all(selected & units for units in _requirements(active, eligible, options))]
    return tuple(RouteResult(route.id, route.name, tuple(choice for choice in route.choices
                            if any(choice in choices for choices in compatible)))
                 for route in game.route_restrictions)


def draft_valentia(game, options, explicit_required=()):
    quotas = _validate_options(options)
    required = _slot_ids(game, options.required_characters)
    excluded = _slot_ids(game, options.excluded_characters)
    if options.require_lords:
        required.update(LORDS)
    free = (required if options.require_lords else _slot_ids(game, explicit_required)) & LORDS if not options.lords_count_toward_size else set()
    if required & excluded:
        raise ValueError("A character cannot be both required and excluded")
    if options.thabes_size is not None and options.thabes_size > options.team_size + len(free):
        raise ValueError("Thabes subset exceeds the draft roster")
    eligible = {character.id for character in game.characters} - excluded
    scenarios = list(_scenarios(game, options, eligible))
    rng = random.Random(options.seed)
    rng.shuffle(scenarios)
    for choices, armies, candidates, active in scenarios:
        requirements = _requirements(active, candidates, options)
        selected = _solve(candidates, required, free, requirements, quotas, armies, options.team_size, rng)
        if selected is not None:
            break
    else:
        raise ValueError("No legal team satisfies the requested size, armies, routes and chapter coverage")

    drafted, free_entries = [], []
    requirements_by_unit = []
    for character in game.characters:
        unit = character.id
        if unit not in selected:
            continue
        if unit in FLEXIBLE and armies[unit] == "celica":
            character = replace(character, recruitment_chapter_ids=("2:zofia-castle",),
                                recruitment_requirement=f"Leave {character.name} in Ram; recruit with Celica at the end of Act 2")
        elif unit in FLEXIBLE:
            character = replace(character, recruitment_chapter_ids=("1:ram-woods",))
        (free_entries if unit in free else drafted).append(DraftEntry(unit, (character,)))
        if character.recruitment_requirement and options.campaign == "story":
            requirements_by_unit.append((unit, character.recruitment_requirement))

    supports = drafted_supports(game.supports, selected, armies, options)
    routes = _route_results(game, scenarios, selected, armies, options)
    required_maps = {support.dlc_chapter_id for support in supports if support.dlc_chapter_id}
    if options.campaign == "story":
        required_maps.update(chapter for unit in selected for chapter in RECRUITMENT_MAPS.get(unit, ()))
        desert = routes[0]
        if desert.required and ("3:grieth" in required_maps or "desert" in options.route_choices):
            required_maps.update(("3:desert-stronghold", "3:grieth",
                                  "3:northern-desert" if choices[0].id == "recruit-sonya" else "3:southern-desert"))
    required_chapters = tuple(chapter for chapter in chapters(armies, candidates) if chapter.id in required_maps)
    thabes = ()
    if options.thabes_size is not None:
        leader = rng.choice(sorted(selected & LORDS))
        thabes = tuple([leader] + rng.sample(sorted(selected - {leader}), options.thabes_size - 1))
    coverage = []
    for chapter in active:
        usable = selected & set(chapter.available_character_ids)
        if chapter.id == "6:thabes" and thabes:
            usable &= set(thabes)
        coverage.append(ChapterCoverage(chapter, tuple(sorted(usable))))
    assignments, paths, pitchforks = assign_classes(selected, options, rng)
    details = ValentiaDetails(tuple(ArmyAssignment(unit, armies[unit]) for unit in sorted(selected)), paths,
                             tuple(requirements_by_unit), thabes, pitchforks)
    return DraftResult(game.id, options.campaign, False, tuple(drafted), tuple(free_entries), supports, routes,
                       required_chapters, tuple(coverage), options.include_postlude or options.campaign == "act6",
                       coverage_feasible=all(item.covered for item in coverage if map_required("fe15", item.chapter, options, required_maps)) and (
                           not any(item.chapter.id == "6:thabes" for item in coverage) or bool(selected & LORDS)),
                       class_assignments=assignments, valentia=details)
