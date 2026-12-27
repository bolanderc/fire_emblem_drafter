"""Generate feasible Awakening teams without committing the player's marriages."""

import itertools
import random
from dataclasses import replace
from functools import lru_cache

from ...drafting.engine import _slot_ids
from ...drafting.contract import family_supports_feasible, map_required
from ...drafting.options import FE13Options
from ...drafting.result import (
    AwakeningDetails, ChapterCoverage, ChildParentChoices, ClassAssignment, DraftEntry,
    DraftResult, MarriageValidation, ParentChoice,
)
from .chapters import available_maps
from .classes import PROMOTIONS, accessible_classes, class_paths, pair_up_class_bonuses, recruitment_class
from .data import (
    BY_ID, CHILDREN, DLC_CLASS_MAP, FIXED_PARENT, LORDS, MAIDEN,
    OPTIONAL_CHILDREN, PARALOGUES, SPOTPASS,
)
from .family import solve_family
from .supports import make_support, marriage_candidates, ordinary_points, pair


def _available(options):
    return set(BY_ID) if options.include_spotpass_paralogues else set(BY_ID) - SPOTPASS


def _choose_roster(gender, available, eligible, required, free, options, rng):
    size = options.team_size + len(free)
    if len(required) > size or len(eligible) < size:
        return None
    if options.require_chapter_coverage and not required & (LORDS | {"lissa", "frederick", "sully", "virion"}):
        cores = [required | {unit} for unit in sorted(eligible & (LORDS | {"lissa", "frederick", "sully", "virion"}))]
        rng.shuffle(cores)
    else:
        cores = [required]
    for core in cores:
        if len(core) > size:
            continue
        adults = eligible - CHILDREN
        required_children = core & CHILDREN
        optional = sorted((eligible & CHILDREN) - required_children)
        preferred = core | set(rng.sample(sorted(eligible - core), size - len(core)))
        preferred_children = preferred & CHILDREN
        subsets = [frozenset(group) | required_children for count in range(len(optional) + 1)
                   if len(core - CHILDREN) + len(required_children) + count <= size
                   and len(adults) + len(required_children) + count >= size
                   for group in itertools.combinations(optional, count)]
        rng.shuffle(subsets)
        subsets.sort(key=lambda children: len(children ^ preferred_children))
        for children in subsets:
            pool = adults | children
            solution = solve_family(gender, available, children, core | children, pool, size,
                                    options.parent_draft_policy, options.required_marriages)
            if solution is not None:
                selected = set(solution.required_roster)
                selected.update(rng.sample(sorted(pool - selected), size - len(selected)))
                return selected
    return None


def _oracle(gender, available, selected, policy, required_marriages, dlc, rules):
    @lru_cache(maxsize=None)
    def query(extra=(), recruit=(), forbidden=()):
        return solve_family(gender, available, selected & CHILDREN, selected, selected, len(selected),
                            policy, required_marriages + extra, rules, dlc, recruit_children=recruit,
                            forbidden_marriages=forbidden)
    return query


def _options_for_child(child, gender, available, query):
    fixed = FIXED_PARENT[child]
    candidates = marriage_candidates(fixed, gender, available)
    if child == "lucina":
        candidates += (MAIDEN,)
    return tuple((parents, witness) for candidate in candidates
                 for parents in (pair(fixed, candidate),)
                 for witness in (query((parents,), (child,)),) if witness is not None)


def _grandparent_choices(child, parents, gender, available, query):
    if child != "morgan":
        return ()
    spouse = next(parent for parent in parents if parent != "robin")
    if spouse not in CHILDREN:
        return ()
    fixed = FIXED_PARENT[spouse]
    candidates = marriage_candidates(fixed, gender, available)
    if spouse == "lucina":
        candidates += (MAIDEN,)
    return tuple(grandparents for candidate in candidates for grandparents in (pair(fixed, candidate),)
                 if query(tuple(sorted((parents, grandparents))), (child,)) is not None)


def _class_assignments(selected, gender, available, options):
    rules = {}
    paths = {}
    rng = random.Random(options.seed)
    if options.randomize_classes:
        for unit in sorted(selected):
            if unit in CHILDREN:
                query = _oracle(gender, available, selected, options.parent_draft_policy,
                                options.required_marriages, options.include_dlc_classes, rules)
                choices = {path for parents, _ in _options_for_child(unit, gender, available, query)
                           for grandparents in (_grandparent_choices(unit, parents, gender, available, query) or ((),))
                           for path in class_paths(unit, gender, parents, options.include_dlc_classes, grandparents)}
            else:
                choices = class_paths(unit, gender, dlc=options.include_dlc_classes)
            paths[unit] = rng.choice(sorted(choices))
            if unit in CHILDREN:
                rules[unit] = paths[unit][0]
    return paths, rules


def _parent_choice(child, parents, gender, dlc, grandparents):
    def optional_maps(members):
        return {f"story:{BY_ID[unit][4]}" for unit in members
                if unit != MAIDEN and BY_ID[unit][4] in PARALOGUES}

    required = optional_maps(parents)
    if grandparents:
        required.update(set.intersection(*(optional_maps(variant) for variant in grandparents)))
    classes = {class_id for variant in grandparents or ((),)
               for class_id in accessible_classes(child, gender, parents, dlc, variant)}
    return ParentChoice(parents, recruitment_class(child, parents), tuple(sorted(classes)),
                        tuple(sorted(required)), grandparents)


def _support_pool(selected, gender, parent_choices, query):
    result = []
    for first, second in itertools.combinations(sorted(selected), 2):
        points = ordinary_points(first, second, gender)
        family_pairs = set()
        for child, other in ((first, second), (second, first)):
            family_pairs.update(choice.parent_ids for choice in parent_choices.get(child, ())
                                if other in choice.parent_ids)
        if first in CHILDREN and second in CHILDREN:
            shared = {choice.parent_ids for choice in parent_choices.get(first, ())} & {
                choice.parent_ids for choice in parent_choices.get(second, ())}
            family_pairs.update(parents for parents in shared if query((parents,), (first, second)) is not None)
        can_marry = len(points) == 4 and query((pair(first, second),)) is not None
        if points and family_pairs and query(forbidden=tuple(sorted(family_pairs))) is None:
            points = ()  # The ordinary conversation is replaced by a family conversation in every valid plan.
        if points or family_pairs:
            result.append(make_support((first, second), points, tuple((parents,) for parents in sorted(family_pairs)),
                                       can_marry))
    return tuple(result)


def draft_awakening(game, options, explicit_required=()):
    if options.avatar_gender not in ("male", "female", "random"):
        raise ValueError("Avatar gender must be male, female or random")
    if options.parent_draft_policy not in ("any", "fixed", "both"):
        raise ValueError("Parent draft policy must be any, fixed or both")
    if options.route_choices:
        raise ValueError("Awakening has no exclusive story routes; use required_marriages")
    if any(not isinstance(members, (tuple, list)) or len(members) != 2
           or any(not isinstance(unit, str) for unit in members) for members in options.required_marriages):
        raise ValueError("Required marriages must contain pairs of character IDs")
    options = replace(options, required_marriages=tuple(tuple(members) for members in options.required_marriages))
    available = _available(options)
    required = _slot_ids(game, options.required_characters)
    excluded = _slot_ids(game, options.excluded_characters)
    if options.require_lords:
        required.update(LORDS)
    if required & excluded:
        raise ValueError("A character cannot be both required and excluded")
    eligible = available - excluded
    if not options.include_children:
        eligible -= OPTIONAL_CHILDREN
    if not required <= eligible:
        raise ValueError("A required character is unavailable with these Awakening options")
    free = (required if options.require_lords else _slot_ids(game, explicit_required)) & LORDS if not options.lords_count_toward_size else set()
    if len(required - free) > options.team_size:
        raise ValueError("Team size is smaller than the number of required draft slots")

    rng = random.Random(options.seed)
    genders = ["male", "female"] if options.avatar_gender == "random" else [options.avatar_gender]
    rng.shuffle(genders)
    for gender in genders:
        selected = _choose_roster(gender, available, eligible, required, free, options, rng)
        if selected is not None:
            break
    else:
        raise ValueError("No legal Awakening draft satisfies the requested team, marriages and coverage")

    paths, rules = _class_assignments(selected, gender, available, options)
    query = _oracle(gender, available, selected, options.parent_draft_policy,
                    options.required_marriages, options.include_dlc_classes, rules)
    witnesses = {query()}
    choices = {}
    for child in sorted(selected & CHILDREN | {"lucina"}):
        parent_options = _options_for_child(child, gender, available, query)
        choices[child] = tuple(_parent_choice(child, parents, gender, options.include_dlc_classes,
                                             _grandparent_choices(child, parents, gender, available, query))
                               for parents, _ in parent_options)
        witnesses.update(witness for _, witness in parent_options)
    # Each additional child paralogue may be reached by some legal marriage,
    # including when its recruit is undrafted. Keep the witness for coverage.
    for child in sorted(OPTIONAL_CHILDREN):
        witness = query((), (child,))
        if witness is not None:
            witnesses.add(witness)

    assignments = []
    pair_up_classes = set()
    for unit in BY_ID:
        if unit not in selected:
            continue
        canon_options = {choice.recruitment_class_id for choice in choices.get(unit, ())} or {recruitment_class(unit)}
        canon = next(iter(canon_options)) if len(canon_options) == 1 else ""
        promotions = PROMOTIONS.get(canon, ())
        assigned, promotion = paths.get(unit, (canon, promotions[0] if len(promotions) == 1 else ""))
        assignments.append(ClassAssignment(unit, canon, assigned, promotion))
        pair_up_classes.update((canon_options | {assigned, promotion}) - {""})
    dlc_maps = {DLC_CLASS_MAP[assignment.assigned_class_id] for assignment in assignments
                if assignment.assigned_class_id in DLC_CLASS_MAP}

    compatible_maps = {}
    report_dlc = set(DLC_CLASS_MAP.values()) if options.include_dlc_classes else dlc_maps
    schedules = [available_maps(witness, options.include_spotpass_paralogues, report_dlc) for witness in witnesses]
    for schedule in schedules:
        for number, units in schedule.items():
            compatible_maps.setdefault(number, set()).update(units)
    # Include both selected and any free required lord in coverage, but never
    # a recruit used solely as an undrafted marriage prerequisite.
    chapter_coverage = tuple(ChapterCoverage(
        replace(chapter, available_character_ids=tuple(unit for unit in BY_ID if unit in compatible_maps[chapter.number])),
        tuple(unit for unit in BY_ID if unit in selected & compatible_maps[chapter.number]),
    ) for chapter in game.chapters if chapter.number in compatible_maps)
    required_maps = {BY_ID[unit][4] for unit in selected if BY_ID[unit][4] in PARALOGUES} | dlc_maps
    # A parent recruitment map can be unavoidable even when no individual
    # child has just one parent option. Verify that removing its recruit makes
    # every compatible family impossible before labelling the map required.
    for unit in sorted(available - selected):
        number = BY_ID[unit][4]
        if number not in PARALOGUES or number in required_maps:
            continue
        if solve_family(gender, available - {unit}, selected & CHILDREN, selected, selected, len(selected),
                        options.parent_draft_policy, options.required_marriages, rules,
                        options.include_dlc_classes) is None:
            required_maps.add(number)
    required_chapters = tuple(coverage.chapter for coverage in chapter_coverage if coverage.chapter.number in required_maps)
    required_ids = {chapter.id for chapter in required_chapters}
    feasible = any(all(selected & schedule.get(chapter.number, set()) for chapter in game.chapters
                       if map_required(game.id, chapter, options, required_ids)
                       and (chapter.number in schedule or chapter.id in required_ids))
                   for schedule in schedules)
    supports = _support_pool(selected, gender, choices, query)
    details = AwakeningDetails(
        gender, options.parent_draft_policy, options.required_marriages,
        tuple(ChildParentChoices(child, choices[child]) for child in BY_ID if child in selected & CHILDREN),
        tuple(next(parent for parent in choice.parent_ids if parent != "chrom") for choice in choices["lucina"]),
        pair_up_class_bonuses(pair_up_classes), options.include_spotpass_paralogues,
        options.include_dlc_classes, options.randomize_classes,
    )
    entries = tuple(DraftEntry(character.id, (character,)) for character in game.characters if character.id in selected)
    return DraftResult(game.id, options.campaign, False, tuple(entry for entry in entries if entry.id not in free),
                       tuple(entry for entry in entries if entry.id in free), supports, (), required_chapters,
                       chapter_coverage, coverage_feasible=feasible,
                       class_assignments=tuple(assignments), awakening=details)


def validate_awakening_marriages(result, marriages, *, complete=True):
    """Check a complete or extendable partial choice against the original draft."""
    details = result.awakening
    if result.game_id != "fe13" or details is None:
        raise ValueError("Marriage validation requires an Awakening draft")
    marriages = tuple(marriages)
    if any(not isinstance(members, (tuple, list)) or len(members) != 2
           or any(not isinstance(unit, str) for unit in members) for members in marriages):
        return MarriageValidation(False, "Marriages must contain pairs of character IDs")
    selected = {character.id for character in result.characters}
    available = set(BY_ID) if details.include_spotpass_paralogues else set(BY_ID) - SPOTPASS
    rules = {assignment.character_id: assignment.assigned_class_id for assignment in result.class_assignments
             if details.randomize_classes and assignment.character_id in CHILDREN}
    solution = solve_family(details.avatar_gender, available, selected & CHILDREN, selected, selected,
                            len(selected), details.parent_draft_policy, details.required_marriages + marriages,
                            rules, details.include_dlc_classes, complete)
    if solution is None:
        return MarriageValidation(False, "The marriages conflict with recruitment, class, parent or marriage requirements")
    if result.required_support_character_ids:
        unmarked = replace(result, required_support_character_ids=())
        if not family_supports_feasible(result, details.required_marriages + marriages, complete,
                                       lambda pairs: bool(validate_awakening_marriages(unmarked, pairs, complete=False))):
            return MarriageValidation(False, "The marriages cannot satisfy all required support partners")
    return MarriageValidation(True, "")
