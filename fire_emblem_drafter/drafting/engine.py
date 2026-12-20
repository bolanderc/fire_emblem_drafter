import itertools
import random
from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple

from ..models import Character, Game, RouteChoice
from .options import DraftOptions
from .result import DraftEntry, DraftResult, RouteResult


@dataclass
class _Scenario:
    choices: Tuple[RouteChoice, ...]
    entries: Dict[str, DraftEntry]


def _entries(characters: Iterable[Character]) -> Dict[str, DraftEntry]:
    slots = {}
    for character in characters:
        slots.setdefault(character.slot_id, []).append(character)
    return {
        slot_id: DraftEntry(slot_id, tuple(members))
        for slot_id, members in slots.items()
    }


def _eligible_scenarios(game: Game, options: DraftOptions, campaigns: set) -> List[_Scenario]:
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
        available_chapters = {
            chapter.id for chapter in game.chapters
            if chapter.campaign in campaigns
            and (chapter.route_choice_id is None or chapter.route_choice_id in chosen)
        }
        characters = (
            character for character in game.characters
            if character.id not in excluded
            and available_chapters.intersection(character.recruitment_chapter_ids)
        )
        scenarios.append(_Scenario(choices, _entries(characters)))
    return scenarios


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


def draft(game: Game, options: DraftOptions) -> DraftResult:
    """Generate a legal roster and report every compatible route choice."""
    if options.campaign not in game.campaigns:
        raise ValueError(f"Unknown campaign: {options.campaign}")
    if isinstance(options.team_size, bool) or not isinstance(options.team_size, int) or options.team_size < 0:
        raise ValueError("Team size must be a nonnegative integer")
    if options.include_lyn and (not game.prelude_campaign or options.campaign == game.prelude_campaign):
        raise ValueError("A prelude requires a supported main campaign")
    campaigns = {options.campaign}
    if options.include_lyn:
        campaigns.add(game.prelude_campaign)
    chapter_ids = {chapter.id for chapter in game.chapters if chapter.campaign in campaigns}
    campaign_characters = tuple(
        character for character in game.characters
        if chapter_ids.intersection(character.recruitment_chapter_ids)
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
        free_slots.update(required & lord_slots)
    if required & excluded:
        raise ValueError("A character cannot be both required and excluded")
    if not required <= campaign_slots.keys():
        raise ValueError("A required character is unavailable in the selected campaign")
    # Character-level requirements matter when multiple characters share a draft slot.
    available_ids = {character.id for character in campaign_characters}
    all_ids = {character.id for character in game.characters}
    if not set(options.required_characters).intersection(all_ids) <= available_ids:
        raise ValueError("A required character is unavailable in the selected campaign")

    counted_required = required - free_slots
    if len(counted_required) > options.team_size:
        raise ValueError("Team size is smaller than the number of required draft slots")
    valid_scenarios = []
    for scenario in _eligible_scenarios(game, options, campaigns):
        eligible = set(scenario.entries) - excluded
        if required <= eligible and len(eligible - free_slots) >= options.team_size:
            scenario.entries = {
                key: entry for key, entry in scenario.entries.items() if key in eligible
            }
            valid_scenarios.append(scenario)
    if not valid_scenarios:
        raise ValueError("No legal team satisfies the requested size, characters and routes")

    rng = random.Random(options.seed)
    scenario = rng.choice(valid_scenarios)
    candidates = [key for key in scenario.entries if key not in required]
    picked = counted_required | set(rng.sample(candidates, options.team_size - len(counted_required)))
    selected = picked | free_slots
    drafted = tuple(entry for key, entry in scenario.entries.items() if key in picked)
    free = tuple(entry for key, entry in scenario.entries.items() if key in free_slots)

    # A route used while sampling need not be a requirement of the final team.
    compatible = [candidate for candidate in valid_scenarios if selected <= candidate.entries.keys()]
    compatible_choice_ids = {choice.id for candidate in compatible for choice in candidate.choices}
    routes = tuple(
        RouteResult(
            restriction.id, restriction.name,
            tuple(choice for choice in restriction.choices if choice.id in compatible_choice_ids),
        )
        for restriction in game.route_restrictions
        if options.campaign in restriction.campaigns
    )
    support_ids = {
        character.id for entry in drafted + free for character in entry.characters
        if not character.free
    }
    supports = tuple(
        support for support in game.supports
        if options.campaign in game.support_campaigns and set(support.character_ids) <= support_ids
    )
    required_chapter_ids = set()
    for entry in drafted + free:
        for character in entry.characters:
            joins = [chapter for chapter in game.chapters if chapter.id in character.recruitment_chapter_ids
                     and chapter.campaign in campaigns]
            if len(joins) == 1 and joins[0].optional:
                required_chapter_ids.add(joins[0].id)
    required_chapters = tuple(chapter for chapter in game.chapters if chapter.id in required_chapter_ids)

    return DraftResult(game.id, options.campaign, options.include_lyn, drafted, free, supports, routes, required_chapters)
