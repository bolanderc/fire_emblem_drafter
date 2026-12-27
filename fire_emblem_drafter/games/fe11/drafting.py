"""Shadow Dragon route and survivor constraints."""

import itertools
import random
from dataclasses import replace

from ...drafting.coverage import covering_quota_slots
from ...drafting.contract import map_required
from ...drafting.engine import _slot_ids
from ...drafting.options import FE11Options
from ...drafting.result import ChapterCoverage, DraftEntry, DraftResult, PrologueCasualties, RouteResult
from .classes import assign_classes
from .data import CHAPTER_ORDER, GAIDEN_RECRUITS, PROLOGUE_COMPANIONS, RECRUITMENT, SURVIVOR_GAIDENS
from .supports import rank_for_points


def _route_choices(game, options):
    alternatives = []
    if set(options.route_choices) - {restriction.id for restriction in game.route_restrictions}:
        raise ValueError("Unknown Shadow Dragon route restriction")
    for restriction in game.route_restrictions:
        requested = options.route_choices.get(restriction.id)
        choices = tuple(
            choice for choice in restriction.choices
            if (requested is None or choice.id == requested)
            and (options.include_gaidens or choice.id != "nagi")
        )
        if not choices:
            raise ValueError(f"Unavailable route choice for {restriction.id}")
        alternatives.append(choices)
    return itertools.product(*alternatives)


# Sacrificing undrafted units must leave unique recruiters alive until the
# later recruitment, even when those recruiters are outside the draft.
_PROTECTED_RECRUITERS = (
    ("caeda", frozenset(("roger", "jake")), ("6x",)),
    ("midia", frozenset(("astram",)), ("12x",)),
    ("bantu", frozenset(("tiki",)), ("12x", "17x")),
)


def _scenario_requirements(chapters, eligible, total_size, norne, reservations, options):
    requirements = []
    if options.require_chapter_coverage:
        requirements.extend((set(chapter.available_character_ids) & eligible, 1) for chapter in chapters
                            if map_required("fe11", chapter, options))
    if options.campaign == "normal":
        survivor_limit = 3 if norne else 4
        requirements.append((eligible - PROLOGUE_COMPANIONS, max(0, total_size - survivor_limit)))
    join = RECRUITMENT[options.campaign]
    for chapter in chapters:
        if chapter.number not in SURVIVOR_GAIDENS:
            continue
        checkpoint = CHAPTER_ORDER[chapter.number[:-1]]
        # The mandatory Marth and any preserved undrafted recruiter occupy
        # places even when the user did not draft those characters.
        protected = {"marth"} | {
            recruiter for recruiter, _, checkpoints in reservations if chapter.number in checkpoints
        }
        other_early = {unit for unit in eligible - protected if CHAPTER_ORDER[join[unit]] <= checkpoint}
        requirements.append((eligible - other_early, max(0, total_size - (15 - len(protected)))))
    return requirements


def _scenarios(game, options, eligible, required, total_size):
    """Enumerate legal story choices, optional maps and necessary survivors."""
    campaign_maps = tuple(chapter for chapter in game.chapters if chapter.campaign == options.campaign)
    gaiden_subsets = [
        frozenset(group)
        for count in range(len(SURVIVOR_GAIDENS) + 1)
        for group in itertools.combinations(SURVIVOR_GAIDENS, count)
    ] if options.include_gaidens else [frozenset()]
    norne_states = (False, True) if options.campaign == "normal" else (False,)
    for choices in _route_choices(game, options):
        excluded = {unit for choice in choices for unit in choice.excluded_character_ids}
        enter_24x = any(choice.id == "nagi" for choice in choices)
        for gaidens, norne in itertools.product(gaiden_subsets, norne_states):
            selected_gaidens = gaidens | ({"24x"} if enter_24x else set())
            available = eligible - excluded - {
                unit for number, unit in GAIDEN_RECRUITS.items() if number not in selected_gaidens
            }
            if not norne:
                available -= {"norne"}
            scenario_required = required | ({"norne"} if norne else set())
            if not scenario_required <= available:
                continue
            chapters = tuple(
                chapter for chapter in campaign_maps
                if not chapter.optional or chapter.number in selected_gaidens
            )
            relevant = tuple(
                group for group in _PROTECTED_RECRUITERS
                if gaidens.intersection(group[2]) and available.intersection(group[1])
            )
            for keep in itertools.product((False, True), repeat=len(relevant)):
                reservations = tuple(group for group, preserve in zip(relevant, keep) if preserve)
                blocked = set().union(*(group[1] for group, preserve in zip(relevant, keep) if not preserve))
                scenario_eligible = available - blocked
                if (not scenario_required <= scenario_eligible
                        or len(scenario_eligible) < total_size):
                    continue
                requirements = _scenario_requirements(
                    chapters, scenario_eligible, total_size, norne, reservations, options,
                )
                yield choices, chapters, scenario_eligible, scenario_required, requirements


def _satisfies(requirements, selected):
    return all(len(candidates & selected) >= count for candidates, count in requirements)


def _prologue_casualties(selected, rng):
    undrafted = sorted(PROLOGUE_COMPANIONS - selected)
    decoy = rng.choice(undrafted)
    other_losses = (rng.choice([unit for unit in undrafted if unit != decoy]),) if "norne" in selected else ()
    return PrologueCasualties(decoy, other_losses)


def draft_shadow_dragon(game, options, explicit_required=()):
    roster = {character.id: character for character in game.characters
              if character.id in RECRUITMENT[options.campaign]}
    required = _slot_ids(game, options.required_characters)
    excluded = _slot_ids(game, options.excluded_characters)
    if options.require_lords:
        required.add("marth")
    if required & excluded:
        raise ValueError("A character cannot be both required and excluded")
    eligible = set(roster) - excluded
    if not required <= eligible:
        raise ValueError("A required character is unavailable in the selected campaign")
    free = {"marth"} if "marth" in (required if options.require_lords else _slot_ids(game, explicit_required)) and not options.lords_count_toward_size else set()
    total_size = options.team_size + len(free)
    if len(required) > total_size:
        raise ValueError("Team size is smaller than the number of required draft slots")
    scenarios = list(_scenarios(game, options, eligible, required, total_size))
    rng = random.Random(options.seed)
    shuffled = scenarios[:]
    rng.shuffle(shuffled)
    for _, _, candidates, forced, requirements in shuffled:
        budget = total_size - len(forced)
        if budget < 0:
            continue
        covered = covering_quota_slots(requirements, forced, budget, rng)
        if covered is None:
            continue
        selected = forced | covered
        selected.update(rng.sample(sorted(candidates - selected), total_size - len(selected)))
        break
    else:
        raise ValueError("No legal Shadow Dragon team satisfies the requested size, routes and survivor limits")

    compatible = [
        scenario for scenario in scenarios
        if selected <= scenario[2] and scenario[3] <= selected and _satisfies(scenario[4], selected)
    ]
    choice_ids = {choice.id for choices, *_ in compatible for choice in choices}
    routes = tuple(RouteResult(restriction.id, restriction.name, tuple(
        choice for choice in restriction.choices if choice.id in choice_ids
    )) for restriction in game.route_restrictions)
    casualties = _prologue_casualties(selected, rng) if options.campaign == "normal" else None
    losses = ({casualties.decoy_character_id, *casualties.additional_loss_character_ids}
              if casualties else set())
    compatible_chapters = {}
    maximum_shared_maps = {support.character_ids: 0 for support in game.supports
                           if set(support.character_ids) <= selected}
    for _, chapters, candidates, *_ in compatible:
        for chapter in chapters:
            available = set(chapter.available_character_ids) & candidates
            if not chapter.number.startswith("p"):
                available -= losses
            compatible_chapters.setdefault(chapter.id, set()).update(available)
        for pair in maximum_shared_maps:
            shared = sum(set(pair) <= set(chapter.available_character_ids) for chapter in chapters)
            maximum_shared_maps[pair] = max(maximum_shared_maps[pair], shared)

    chapter_coverage = tuple(
        ChapterCoverage(
            replace(chapter, available_character_ids=tuple(
                unit for unit in chapter.available_character_ids if unit in compatible_chapters[chapter.id]
            )),
            tuple(unit for unit in chapter.available_character_ids
                  if unit in selected & compatible_chapters[chapter.id]),
        )
        for chapter in game.chapters if chapter.id in compatible_chapters
    )
    required_gaidens = {number for number, unit in GAIDEN_RECRUITS.items() if unit in selected}
    if options.route_choices.get("finale") == "nagi":
        required_gaidens.add("24x")
    required_chapters = tuple(
        coverage.chapter for coverage in chapter_coverage if coverage.chapter.number in required_gaidens
    )
    required_ids = {chapter.id for chapter in required_chapters}
    feasible = any(all(selected & set(chapter.available_character_ids) & candidates
                       for chapter in chapters if map_required(game.id, chapter, options, required_ids))
                   for _, chapters, candidates, *_ in compatible)
    supports = tuple(
        replace(support, maximum_rank=rank_for_points(
            support.starting_points + maximum_shared_maps[support.character_ids],
            support.chapter_requirements,
        ))
        for support in game.supports if support.character_ids in maximum_shared_maps
    )
    drafted = tuple(DraftEntry(unit, (character,)) for unit, character in roster.items()
                    if unit in selected - free)
    free_entries = tuple(DraftEntry(unit, (character,)) for unit, character in roster.items() if unit in free)
    # Roster selection and class selection use independent seeded RNGs.
    # Optional maps can be skipped; a slot unlocked in an earlier reachable
    # preparation remains available in a later preparation.
    assignments = assign_classes(
        game, selected, options.campaign, [coverage.chapter.number for coverage in chapter_coverage],
        options.randomize_classes, random.Random(options.seed),
    )
    return DraftResult(
        game.id, options.campaign, False, drafted, free_entries, supports, routes,
        required_chapters=required_chapters, chapter_coverage=chapter_coverage,
        class_assignments=assignments, prologue_casualties=casualties, coverage_feasible=feasible,
    )
