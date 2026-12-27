"""Radiant Dawn constraints on top of the shared bounded coverage search."""

import itertools
import random
from dataclasses import replace

from ...drafting.coverage import covering_quota_slots
from ...drafting.contract import is_exempt
from ...drafting.engine import _slot_ids
from ...drafting.options import FE10Options
from ...drafting.result import ChapterCoverage, DraftEntry, DraftResult, RouteResult, TowerResult
from ..fe9 import FE9
from .data import (
    ARMIES, ARMY_MAPS, COMMANDERS, DEFECTOR_MAPS, DEFECTORS, FLEXIBLE_UNITS,
    HERONS, NEW_GAME_PLUS, PROTAGONISTS, TOWER_LATE, TOWER_MANDATORY, TOWER_MAPS,
)
from .supports import bond


def _route_scenarios(game, options, eligible):
    restrictions = {restriction.id: restriction for restriction in game.route_restrictions}
    if set(options.route_choices) - restrictions.keys():
        raise ValueError("Unknown Radiant Dawn route restriction")
    alternatives = []
    for restriction in game.route_restrictions:
        requested = options.route_choices.get(restriction.id)
        choices = tuple(c for c in restriction.choices if requested is None or c.id == requested)
        if not choices:
            raise ValueError(f"Unknown route choice {requested!r} for {restriction.id}")
        alternatives.append(choices)
    for choices in itertools.product(*alternatives):
        defectors = {
            character_id: DEFECTOR_MAPS[choice.id.rsplit("-", 1)[-1]]
            for character_id, choice in zip(DEFECTORS, choices)
        }
        chapters = tuple(
            replace(chapter, available_character_ids=tuple(
                character_id for character_id in chapter.available_character_ids
                if character_id in eligible
                and (not chapter.number.startswith("3-") or character_id not in defectors
                     or chapter.number in defectors[character_id])
            ))
            for chapter in game.chapters
        )
        yield choices, chapters


def _army_requirements(chapters, pinned_army=None, pinned_units=frozenset()):
    """Hall's conditions for three armies to have distinct usable units.

    Every unit eligible on an army's first map remains eligible on its
    second map. Later arrivals cannot satisfy the first map's requirement.
    """
    first_maps = {chapter.number: set(chapter.available_character_ids) for chapter in chapters}
    candidates = [
        first_maps[first] - (pinned_units if army != pinned_army else set())
        for army, first, *_ in ARMIES
    ]
    return [
        (set().union(*group), count)
        for count in range(1, len(candidates) + 1)
        for group in itertools.combinations(candidates, count)
    ]


def _coverage_requirements(chapters):
    return [
        (set(chapter.available_character_ids), 1)
        for chapter in chapters if chapter.number not in ARMY_MAPS and not is_exempt("fe10", chapter)
    ] + _army_requirements(chapters)


def _satisfies(requirements, selected):
    return all(len(candidates & selected) >= count for candidates, count in requirements)


def _can_assign(chapters, selected, army, units, require_coverage):
    """Check a pinned assignment without choosing or returning an army roster."""
    capacity = next(capacity for name, _, _, capacity, *_ in ARMIES if name == army)
    pinned = set(units) & FLEXIBLE_UNITS
    # All other flexible recruits can fill any remaining initial army slot.
    if len(pinned) > capacity or len(selected & FLEXIBLE_UNITS) > sum(a[3] for a in ARMIES):
        return False
    return not require_coverage or _satisfies(
        _army_requirements(chapters, army, pinned), selected
    )


def _transfer_bonds(game, pairs):
    fe9_pairs = {frozenset(s.character_ids) for s in FE9.supports}
    fe10_ids = {character.id for character in game.characters}
    bonds = {frozenset(s.character_ids): s for s in game.innate_supports}
    used = set()
    for pair in pairs:
        if (not isinstance(pair, (tuple, list)) or len(pair) != 2
                or not all(isinstance(character_id, str) for character_id in pair)
                or frozenset(pair) not in fe9_pairs or used.intersection(pair)):
            raise ValueError("Transferred A supports must be valid, disjoint FE9 support pairs")
        used.update(pair)
        key = frozenset(pair)
        if key <= fe10_ids and key not in bonds:
            bonds[key] = bond(*pair, 5)
    return tuple(bonds.values())


def _tower_result(selected, heron, size, rng, roster_order):
    discretionary = sorted(selected - TOWER_MANDATORY - HERONS - TOWER_LATE)
    count = min(10, len(discretionary)) if size is None else size - 7
    initial = TOWER_MANDATORY | {heron} | set(rng.sample(discretionary, count))
    return TowerResult(
        tuple(character_id for character_id in roster_order if character_id in initial),
        tuple(character_id for character_id in roster_order if character_id in selected & TOWER_LATE),
    )


def _can_share_map(pair, scenarios, selected, tower, require_coverage, ranked):
    """Check co-deployment in at least one compatible scenario and army."""
    pair_ids = set(pair)
    if tower:
        tower_ids = set(tower.initial_character_ids + tower.late_character_ids)
    for _, chapters in scenarios:
        for chapter in chapters:
            if not pair_ids <= set(chapter.available_character_ids):
                continue
            if ranked and chapter.number == "4-e-5":
                continue
            if chapter.number in TOWER_MAPS:
                # At most one heron may enter the Tower. When a subset was
                # requested, its actual membership determines co-deployment.
                if len(pair_ids & HERONS) > 1 or (tower and not pair_ids <= tower_ids):
                    continue
            if chapter.number in ARMY_MAPS:
                army = next(name for name, first, second, *_ in ARMIES
                            if chapter.number in (first, second))
                if not _can_assign(chapters, selected, army, pair, require_coverage):
                    continue
            return True
    return False


def draft_radiant_dawn(game, options, explicit_required=()):
    if options.lord_scope not in ("protagonists", "commanders"):
        raise ValueError("Lord scope must be protagonists or commanders")
    tower_enabled = options.include_tower or options.tower_size is not None
    if options.tower_size is not None and (
        isinstance(options.tower_size, bool) or not isinstance(options.tower_size, int)
        or not 7 <= options.tower_size <= 17
    ):
        raise ValueError("Tower size must be an integer from 7 to 17")
    all_bonds = _transfer_bonds(game, options.transferred_a_supports)
    roster = {character.id: character for character in game.characters if not character.free
              and (options.new_game_plus or character.id not in NEW_GAME_PLUS)}
    required = _slot_ids(game, options.required_characters)
    excluded = _slot_ids(game, options.excluded_characters)
    lords = PROTAGONISTS if options.lord_scope == "protagonists" else COMMANDERS
    if options.require_lords:
        required.update(lords)
    if tower_enabled:
        required.update(TOWER_MANDATORY)
        lords = lords | TOWER_MANDATORY
    if required & excluded:
        raise ValueError("A character cannot be both required and excluded")
    eligible = set(roster) - excluded
    if not required <= eligible:
        raise ValueError("A required character is unavailable in the selected campaign")
    free_lords = ((required if options.require_lords else _slot_ids(game, explicit_required) | (TOWER_MANDATORY if tower_enabled else set())) & lords
                  if not options.lords_count_toward_size else set())

    # A Tower heron is required, even with coverage disabled. When the lord
    # policy is free, enumerate which heron occupies that extra free slot.
    free_heron_choices = [None]
    if tower_enabled and not options.lords_count_toward_size:
        free_heron_choices = sorted(eligible & HERONS)
    scenarios = list(_route_scenarios(game, options, eligible))
    choices = list(itertools.product(scenarios, free_heron_choices))
    rng = random.Random(options.seed)
    rng.shuffle(choices)
    for (route_choices, chapters), free_heron in choices:
        free = free_lords | ({free_heron} if free_heron else set())
        selected_required = required | free
        budget = options.team_size - len(selected_required - free)
        if budget < 0 or len(eligible - free) < options.team_size:
            continue
        requirements = _coverage_requirements(chapters) if options.require_chapter_coverage else []
        if tower_enabled:
            requirements.append((eligible & HERONS, 1))
            if options.tower_size is not None:
                requirements.append((
                    eligible - TOWER_MANDATORY - HERONS - TOWER_LATE, options.tower_size - 7,
                ))
        covered = covering_quota_slots(requirements, selected_required, budget, rng)
        if covered is None:
            continue
        selected = selected_required | covered
        selected.update(rng.sample(sorted(eligible - selected), budget - len(covered)))
        break
    else:
        raise ValueError("No legal Radiant Dawn team satisfies the requested size, characters, routes and coverage")

    compatible = [(routes, maps) for routes, maps in scenarios
                  if not options.require_chapter_coverage
                  or _satisfies(_coverage_requirements(maps), selected)]
    choice_ids = {choice.id for routes, _ in compatible for choice in routes}
    routes = tuple(RouteResult(restriction.id, restriction.name, tuple(
        choice for choice in restriction.choices if choice.id in choice_ids
    )) for restriction in game.route_restrictions)
    drafted = tuple(DraftEntry(character_id, (character,)) for character_id, character in roster.items()
                    if character_id in selected - free)
    free_entries = tuple(DraftEntry(character_id, (character,)) for character_id, character in roster.items()
                         if character_id in free)
    tower = None
    if tower_enabled:
        heron = free_heron or rng.choice(sorted(selected & HERONS))
        tower = _tower_result(selected, heron, options.tower_size, rng, roster)

    coverage_feasible = any(_satisfies(_coverage_requirements(maps), selected) for _, maps in compatible)
    covered_ids = {chapter.id: set() for chapter in game.chapters}
    available_ids = {chapter.id: set() for chapter in game.chapters}
    for _, maps in compatible:
        for chapter in maps:
            available_ids[chapter.id].update(chapter.available_character_ids)
            usable = selected & set(chapter.available_character_ids)
            if chapter.number in ARMY_MAPS:
                army = next(name for name, first, second, *_ in ARMIES
                            if chapter.number in (first, second))
                usable = {unit for unit in usable if _can_assign(
                    maps, selected, army, (unit,), options.require_chapter_coverage
                )}
            if tower and chapter.number in TOWER_MAPS:
                usable &= set(tower.initial_character_ids + tower.late_character_ids)
            covered_ids[chapter.id].update(usable)
    chapter_coverage = tuple(
        ChapterCoverage(
            replace(chapter, available_character_ids=tuple(
                unit for unit in chapter.available_character_ids if unit in available_ids[chapter.id]
            )),
            tuple(unit for unit in chapter.available_character_ids if unit in covered_ids[chapter.id]),
        )
        for chapter in game.chapters
    )

    supports = tuple(support for support in game.supports
                     if set(support.character_ids) <= selected and _can_share_map(
                         support.character_ids, compatible, selected, tower,
                         options.require_chapter_coverage, ranked=True,
                     ))
    innate_supports = tuple(support for support in all_bonds
                            if set(support.character_ids) <= selected and _can_share_map(
                                support.character_ids, compatible, selected, tower,
                                options.require_chapter_coverage, ranked=False,
                            ))
    return DraftResult(
        game.id, options.campaign, False, drafted, free_entries, supports, routes,
        chapter_coverage=chapter_coverage, innate_supports=innate_supports,
        tower=tower, coverage_feasible=coverage_feasible,
    )
