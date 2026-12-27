import itertools
import random
from dataclasses import dataclass, replace
from typing import Dict, Iterable, List, Tuple

from ..models import Chapter, Character, Game, RouteChoice
from .coverage import covering_slots
from .contract import (DraftSearchExhausted, SIDE_CAMPAIGNS, annotate, is_exempt, map_required,
                       prerequisite_map_ids, retainer_options, support_partners, support_required_ids, unsupported_recruits)
from .options import DraftOptionsInput, normalize_options
from .result import ChapterCoverage, DraftEntry, DraftResult, PostludeUnlock, RouteResult


@dataclass
class _Scenario:
    choices: Tuple[RouteChoice, ...]
    entries: Dict[str, DraftEntry]
    chapters: Tuple[Chapter, ...]

    def coverage_requirements(self, game_id, locked_postlude, options, selected=()) -> List[set]:
        """Return the legal slots for each map that needs coverage."""
        slot_by_character = {
            character.id: slot_id
            for slot_id, entry in self.entries.items()
            for character in entry.characters
            if not character.free
        }
        prereqs = prerequisite_map_ids((self.entries[slot] for slot in selected), self.chapters)
        return [
            {slot_by_character[character_id] for character_id in chapter.available_character_ids
             if character_id in slot_by_character}
            for chapter in self.chapters
            # Postgame bonus characters are locked initially, so a starter is
            # required even when story chapter coverage is disabled.
            if (options.require_chapter_coverage and map_required(game_id, chapter, options, prereqs))
            or chapter.campaign == locked_postlude
        ]


def _entries(characters: Iterable[Character]) -> Dict[str, DraftEntry]:
    slots = {}
    for character in characters:
        slots.setdefault(character.slot_id, []).append(character)
    return {
        slot_id: DraftEntry(slot_id, tuple(members))
        for slot_id, members in slots.items()
    }


def _eligible_scenarios(game: Game, options: DraftOptionsInput, campaigns: set) -> List[_Scenario]:
    include_lyn = getattr(options, "include_lyn", False)
    difficulty = getattr(options, "difficulty", "normal")
    linked_gba_games = getattr(options, "linked_gba_games", ())
    completed_story_clears = getattr(options, "completed_story_clears", 1)
    restrictions = tuple(
        restriction for restriction in game.route_restrictions
        if options.campaign in restriction.campaigns
    )
    unknown = set(options.route_choices) - {restriction.id for restriction in restrictions}
    if unknown:
        raise ValueError(f"Unknown or inapplicable route restriction: {', '.join(sorted(unknown))}")
    alternatives = []
    for restriction in restrictions:
        requested = options.route_choices.get(restriction.id)
        choices = tuple(
            choice for choice in restriction.choices
            if requested is None or choice.id == requested
        )
        if not choices:
            raise ValueError(f"Unknown route choice {requested!r} for {restriction.id}")
        alternatives.append(choices)

    scenarios = []
    for choices in itertools.product(*alternatives):
        chosen = {choice.id for choice in choices}
        excluded = {character_id for choice in choices for character_id in choice.excluded_character_ids}
        chapters = tuple(
            chapter for chapter in game.chapters
            if chapter.campaign in campaigns
            and (chapter.route_choice_id is None or chapter.route_choice_id in chosen)
            and (not chapter.requires_prelude or include_lyn)
            and (not chapter.minimum_clear_difficulty or
                 _DIFFICULTIES.index(difficulty) >=
                 _DIFFICULTIES.index(chapter.minimum_clear_difficulty))
            and (not chapter.linked_game_ids or
                 set(chapter.linked_game_ids).intersection(linked_gba_games))
        )
        chapter_ids = {chapter.id for chapter in chapters}
        postlude_active = bool(game.postlude_campaign and game.postlude_campaign in campaigns)
        postlude_starters = {
            character_id for chapter in chapters if chapter.campaign == game.postlude_campaign
            for character_id in chapter.available_character_ids
        }
        characters = (
            character for character in game.characters
            if character.id not in excluded
            and (not character.postlude_minimum_clears or (
                postlude_active and completed_story_clears >= character.postlude_minimum_clears
            ))
            and (chapter_ids.intersection(character.recruitment_chapter_ids)
                 or character.id in postlude_starters
                 or (postlude_active and character.postlude_unlock))
        )
        entries = _entries(characters)
        if postlude_active and game.postlude_uses_clears:
            eligible_ids = {character.id for entry in entries.values() for character in entry.characters}
            chapters = tuple(
                replace(chapter, available_character_ids=tuple(
                    character_id for character_id in chapter.available_character_ids
                    if character_id in eligible_ids
                )) if chapter.campaign == game.postlude_campaign else chapter
                for chapter in chapters
            )
        scenarios.append(_Scenario(choices, entries, chapters))
    return scenarios


_DIFFICULTIES = ("easy", "normal", "hard")


def _slot_ids(game: Game, character_ids: Iterable[str]) -> set:
    by_id = {character.id: character for character in game.characters}
    slots = {character.slot_id for character in game.characters}
    result = set()
    for character_id in character_ids:
        if character_id in by_id:
            result.add(by_id[character_id].slot_id)
        elif character_id in slots:
            result.add(character_id)
        else:
            raise ValueError(f"Unknown character or draft slot: {character_id}")
    return result


def draft(game: Game, options: DraftOptionsInput) -> DraftResult:
    """Generate a roster under the common contract and game-specific mechanics."""
    options = normalize_options(game, options)
    rng = random.Random(options.seed)
    if options.campaign == "random":
        pool = list(options.campaign_pool or tuple(c for c in game.campaigns if c not in SIDE_CAMPAIGNS))
        if not pool:
            raise ValueError("Random campaign selection requires an explicit campaign_pool")
        rng.shuffle(pool)
    else:
        pool = [options.campaign]
    errors = []
    exhausted = False
    for campaign in pool:
        concrete = replace(options, campaign=campaign, campaign_pool=None)
        variants = list(retainer_options(game, concrete))
        if len(variants) > 1:
            rng.shuffle(variants)
        for variant, retainers in variants:
            try:
                return _solve_contract(game, variant, retainers, concrete.required_characters)
            except DraftSearchExhausted as error:
                exhausted = True
                errors.append(str(error))
            except ValueError as error:
                errors.append(str(error))
    if exhausted:
        raise DraftSearchExhausted("Draft search exhausted: " + "; ".join(dict.fromkeys(errors)))
    message = "; ".join(dict.fromkeys(errors)) or "No legal draft satisfies the requested options"
    if options.campaign == "random":
        message = "No compatible campaign: " + message
    raise ValueError(message)


def _solve_contract(game, options, retainers, explicit_required):
    # Branch on unresolved roster constraints. The game solver retains
    # responsibility for recruitment, class and relationship feasibility.
    pending = [(options, 0)]
    visited = set()
    first_error = None
    search_exhausted = False
    rng = random.Random(options.seed)
    limit = 256
    while pending and len(visited) < limit:
        attempt, retries = pending.pop()
        state = (frozenset(attempt.required_characters), frozenset(attempt.excluded_characters), attempt.seed)
        if state in visited:
            continue
        visited.add(state)
        try:
            result = annotate(_draft_native(game, attempt, explicit_required), options, retainers)
        except ValueError as error:
            if isinstance(error, DraftSearchExhausted):
                search_exhausted = True
            if first_error is None:
                first_error = error
            # Some game-specific prerequisites only become known after
            # selecting the roster or its class paths.
            if retries < 8 and (isinstance(error, DraftSearchExhausted)
                                or "recruitment-critical paralogues" in str(error)
                                or "covers required paralogues" in str(error)
                                or "satisfies chapter coverage" in str(error)):
                pending.append((replace(attempt, seed=rng.randrange(2**32)), retries + 1))
            continue
        if options.require_chapter_coverage and not result.coverage_feasible:
            missing = [row for row in result.chapter_coverage if row.coverage_required and not row.covered]
            if not missing:
                if retries < 8:
                    pending.append((replace(attempt, seed=rng.randrange(2**32)), retries + 1))
                else:
                    search_exhausted = True
                continue
            choices = sorted(set(missing[0].chapter.available_character_ids) - set(attempt.excluded_characters))
            rng.shuffle(choices)
            for unit in choices:
                if unit not in attempt.required_characters:
                    pending.append((replace(attempt, required_characters=tuple(sorted(set(attempt.required_characters) | {unit}))), 0))
            # A dynamically required optional map can also be avoided by
            # changing the choice that made the map necessary.
            if missing[0].chapter.optional:
                if retries < 8:
                    pending.append((replace(attempt, seed=rng.randrange(2**32)), retries + 1))
                else:
                    search_exhausted = True
            continue
        if not options.require_recruit_supports:
            return result
        missing = unsupported_recruits(result, options)
        if not missing:
            return replace(result, required_support_character_ids=support_required_ids(result, options))
        unit = missing[0]
        required = set(attempt.required_characters)
        excluded = set(attempt.excluded_characters)
        candidates = next(c.support_partner_ids for c in game.characters if c.id == unit)
        alternatives = sorted(set(candidates) - excluded - required)
        rng.shuffle(alternatives)
        for partner in alternatives:
            pending.append((replace(attempt, required_characters=tuple(sorted(required | {unit, partner}))), 0))
        if unit not in required:
            pending.append((replace(attempt, excluded_characters=tuple(sorted(excluded | {unit}))), 0))
    if pending or search_exhausted:
        raise DraftSearchExhausted("Common roster constraints could not be resolved within the search budget")
    if first_error is not None and len(visited) == 1:
        raise first_error
    raise ValueError("No legal team satisfies the requested coverage and support-partner requirements")


def _draft_native(game: Game, options: DraftOptionsInput, explicit_required=()) -> DraftResult:
    """Dispatch a concrete campaign to its native solver."""
    if game.id == "fe18":
        from ..games.fe18.drafting import draft_fortunes_weave
        return draft_fortunes_weave(game, options, explicit_required)
    if game.id == "fe17":
        from ..games.fe17.drafting import draft_engage
        return draft_engage(game, options, explicit_required)
    if game.id == "fe16":
        from ..games.fe16.drafting import draft_three_houses
        return draft_three_houses(game, options, explicit_required)
    if game.id == "fe15":
        from ..games.fe15.drafting import draft_valentia
        return draft_valentia(game, options, explicit_required)
    if game.id == "fe14":
        from ..games.fe14.drafting import draft_fates
        return draft_fates(game, options, explicit_required)
    if game.id == "fe13":
        from ..games.fe13.drafting import draft_awakening
        return draft_awakening(game, options, explicit_required)
    if game.id == "fe11":
        from ..games.fe11.drafting import draft_shadow_dragon
        return draft_shadow_dragon(game, options, explicit_required)
    if game.id == "fe10":
        from ..games.fe10.drafting import draft_radiant_dawn
        return draft_radiant_dawn(game, options, explicit_required)
    include_lyn = getattr(options, "include_lyn", False)
    include_postlude = getattr(options, "include_postlude", False)
    campaigns = {options.campaign}
    if include_lyn:
        campaigns.add(game.prelude_campaign)
    if include_postlude:
        campaigns.add(game.postlude_campaign)
    postlude_active = bool(game.postlude_campaign and game.postlude_campaign in campaigns)
    if postlude_active and game.postlude_uses_clears:
        completed_story_clears = getattr(options, "completed_story_clears", 1)
        if (isinstance(completed_story_clears, bool)
                or not isinstance(completed_story_clears, int)
                or completed_story_clears < 1):
            raise ValueError("Trial Maps require at least one completed story clear")
        if getattr(options, "difficulty", "normal") not in _DIFFICULTIES:
            raise ValueError("Clear difficulty must be easy, normal or hard")
        if not set(getattr(options, "linked_gba_games", ())) <= {"fe7", "fe8"}:
            raise ValueError("Linked GBA games must be fe7 or fe8")
    locked_postlude = "" if game.postlude_uses_clears else game.postlude_campaign
    scenarios = _eligible_scenarios(game, options, campaigns)
    available_ids = {
        character.id for scenario in scenarios for entry in scenario.entries.values()
        for character in entry.characters
    }
    campaign_characters = tuple(
        character for character in game.characters if character.id in available_ids
    )
    campaign_slots = _entries(campaign_characters)
    required = _slot_ids(game, options.required_characters)
    excluded = _slot_ids(game, options.excluded_characters)
    lord_slots = {character.slot_id for character in campaign_characters if character.is_lord}
    if options.require_lords:
        required.update(lord_slots)
    free_slots = {character.slot_id for character in campaign_characters if character.free}
    required.update(free_slots)
    if not options.lords_count_toward_size:
        free_slots.update(required & lord_slots if options.require_lords else _slot_ids(game, explicit_required) & lord_slots)
    if required & excluded:
        raise ValueError("A character cannot be both required and excluded")
    if not required <= campaign_slots.keys():
        raise ValueError("A required character is unavailable in the selected campaign or route")
    # Character-level requirements matter when multiple characters share a draft slot.
    all_ids = {character.id for character in game.characters}
    required_character_ids = set(options.required_characters).intersection(all_ids)
    if not required_character_ids <= available_ids:
        raise ValueError("A required character is unavailable in the selected campaign or route")

    counted_required = required - free_slots
    if len(counted_required) > options.team_size:
        raise ValueError("Team size is smaller than the number of required draft slots")
    valid_scenarios = []
    for scenario in scenarios:
        eligible = set(scenario.entries) - excluded
        scenario_character_ids = {
            character.id for entry in scenario.entries.values() for character in entry.characters
        }
        if (required <= eligible and required_character_ids <= scenario_character_ids
                and len(eligible - free_slots) >= options.team_size):
            scenario.entries = {
                key: entry for key, entry in scenario.entries.items() if key in eligible
            }
            valid_scenarios.append(scenario)
    if not valid_scenarios:
        raise ValueError("No legal team satisfies the requested size, characters and routes")

    rng = random.Random(options.seed)
    remaining_scenarios = valid_scenarios[:]
    budget = options.team_size - len(counted_required)
    while remaining_scenarios:
        scenario = rng.choice(remaining_scenarios)
        remaining_scenarios.remove(scenario)
        requirements = scenario.coverage_requirements(game.id, locked_postlude, options, required)
        coverage_slots = covering_slots(requirements, required, budget, rng)
        if coverage_slots is not None:
            break
    else:
        if postlude_active and locked_postlude and not options.require_chapter_coverage:
            raise ValueError("No legal team has an available postlude starter")
        if postlude_active and locked_postlude:
            raise ValueError("No legal team covers every required map and has an available postlude starter")
        raise ValueError("No legal team covers every required map")

    candidates = [key for key in scenario.entries if key not in required | coverage_slots]
    picked = counted_required | coverage_slots | set(rng.sample(candidates, budget - len(coverage_slots)))
    selected = picked | free_slots
    drafted = tuple(entry for key, entry in scenario.entries.items() if key in picked)
    free = tuple(entry for key, entry in scenario.entries.items() if key in free_slots)

    # A route used while sampling need not be a requirement of the final team.
    legal_scenarios = [
        candidate for candidate in valid_scenarios
        if selected <= candidate.entries.keys()
        and all(candidate.entries[key] == scenario.entries[key] for key in selected)
    ]
    checked = replace(options, require_chapter_coverage=True)
    covered_scenarios = [candidate for candidate in legal_scenarios
                         if all(selected & slots for slots in candidate.coverage_requirements(
                             game.id, locked_postlude, checked, selected))]
    feasible = bool(covered_scenarios)
    compatible = covered_scenarios if options.require_chapter_coverage and feasible else legal_scenarios
    support_ids = {
        character.id for entry in drafted + free for character in entry.characters
        if not character.free
    }
    supports = tuple(
        support for support in game.supports
        if options.campaign in game.support_campaigns and set(support.character_ids) <= support_ids
    )
    if options.require_recruit_supports:
        # Marginal pairs in mutually exclusive route reports cannot establish
        # one legal support plan. Evaluate all requirements on one witness.
        def unsupported(candidate):
            rows = tuple(ChapterCoverage(chapter, tuple(unit for unit in chapter.available_character_ids
                                                         if unit in support_ids))
                         for chapter in candidate.chapters)
            provisional = DraftResult(game.id, options.campaign, include_lyn, drafted, free, supports, (),
                                      chapter_coverage=rows)
            provisional = replace(provisional, eligible_support_partners=support_partners(provisional))
            return unsupported_recruits(provisional, options)

        evaluated = [(candidate, unsupported(candidate)) for candidate in compatible]
        supported = [candidate for candidate, missing in evaluated if not missing]
        if supported:
            compatible = supported
        else:
            # Return one repairable witness instead of a union which could
            # falsely appear to satisfy every partner requirement.
            compatible = [min(evaluated, key=lambda item: len(item[1]))[0]]
        feasible = any(candidate in covered_scenarios for candidate in compatible)
    compatible_choice_ids = {choice.id for candidate in compatible for choice in candidate.choices}
    routes = tuple(
        RouteResult(
            restriction.id, restriction.name,
            tuple(choice for choice in restriction.choices if choice.id in compatible_choice_ids),
        )
        for restriction in game.route_restrictions
        if options.campaign in restriction.campaigns
    )
    innate_supports = tuple(
        support for support in game.innate_supports
        if set(support.character_ids) <= support_ids
        and (not support.campaigns or campaigns.intersection(support.campaigns))
    )
    required_chapter_ids = set().union(*(prerequisite_map_ids(drafted + free, candidate.chapters)
                                              for candidate in compatible)) if compatible else set()
    required_chapters = tuple(chapter for chapter in game.chapters if chapter.id in required_chapter_ids)

    compatible_chapters = {}
    for candidate in compatible:
        for chapter in candidate.chapters:
            compatible_chapters.setdefault(chapter.id, set()).update(chapter.available_character_ids)
    report_chapters = (
        replace(chapter, available_character_ids=tuple(
            character_id for character_id in chapter.available_character_ids
            if character_id in compatible_chapters[chapter.id]
        )) if game.postlude_uses_clears and chapter.campaign == game.postlude_campaign else chapter
        for chapter in game.chapters if chapter.id in compatible_chapters
    )
    chapter_coverage = tuple(
        ChapterCoverage(chapter, tuple(
            character_id for character_id in chapter.available_character_ids
            if character_id in support_ids
        ))
        for chapter in report_chapters
    )
    postlude_unlocks = tuple(
        PostludeUnlock(character.id, character.postlude_unlock)
        for entry in drafted for character in entry.characters if character.postlude_unlock
    )

    from .promotions import assign_promotions
    class_assignments = assign_promotions(game, options, drafted + free)
    return DraftResult(
        game.id, options.campaign, include_lyn, drafted, free, supports, routes,
        required_chapters, chapter_coverage, postlude_active, postlude_unlocks, innate_supports,
        class_assignments=class_assignments, coverage_feasible=feasible,
    )
