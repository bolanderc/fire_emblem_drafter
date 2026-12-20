from dataclasses import dataclass
from typing import Tuple

from .chapter import Chapter
from .character import Character
from .route import RouteRestriction
from .support import InnateSupport, Support


@dataclass(frozen=True)
class Game:
    id: str
    name: str
    campaigns: Tuple[str, ...]
    characters: Tuple[Character, ...]
    chapters: Tuple[Chapter, ...]
    supports: Tuple[Support, ...]
    route_restrictions: Tuple[RouteRestriction, ...] = ()
    support_campaigns: Tuple[str, ...] = ()
    prelude_campaign: str = ""
    postlude_campaign: str = ""
    postlude_uses_clears: bool = False
    innate_supports: Tuple[InnateSupport, ...] = ()

    def __post_init__(self) -> None:
        characters = {character.id: character for character in self.characters}
        chapters = {chapter.id: chapter for chapter in self.chapters}
        restrictions = {restriction.id for restriction in self.route_restrictions}
        choices = {
            choice.id: restriction
            for restriction in self.route_restrictions
            for choice in restriction.choices
        }
        if len(characters) != len(self.characters) or len(chapters) != len(self.chapters):
            raise ValueError("Character and chapter IDs must be unique")
        if len(restrictions) != len(self.route_restrictions) or len(choices) != sum(
            len(restriction.choices) for restriction in self.route_restrictions
        ):
            raise ValueError("Route restriction and choice IDs must be unique")
        if self.postlude_campaign and self.postlude_campaign not in self.campaigns:
            raise ValueError("Unknown postlude campaign")
        for restriction in self.route_restrictions:
            if not restriction.choices or not set(restriction.campaigns) <= set(self.campaigns):
                raise ValueError(f"Invalid route restriction: {restriction.id}")
            for choice in restriction.choices:
                if not set(choice.excluded_character_ids) <= characters.keys():
                    raise ValueError(f"Unknown character in route choice: {choice.id}")
        for chapter in self.chapters:
            if chapter.campaign not in self.campaigns:
                raise ValueError(f"Unknown chapter campaign: {chapter.id}")
            if chapter.route_choice_id and (
                chapter.route_choice_id not in choices
                or chapter.campaign not in choices[chapter.route_choice_id].campaigns
            ):
                raise ValueError(f"Unknown or inapplicable chapter route: {chapter.id}")
            available = set(chapter.available_character_ids)
            guests = set(chapter.free_guest_character_ids)
            if not (available | guests) <= characters.keys() or available & guests:
                raise ValueError(f"Invalid available characters or guests: {chapter.id}")
            if chapter.requires_prelude and not self.prelude_campaign:
                raise ValueError(f"Chapter requires an undefined prelude: {chapter.id}")
        pairs = set()
        partners = {character.id: set() for character in self.characters}
        for support in self.supports:
            pair = frozenset(support.character_ids)
            if len(pair) != 2 or not pair <= characters.keys() or pair in pairs:
                raise ValueError(f"Invalid support pair: {support.character_ids}")
            pairs.add(pair)
            first, second = support.character_ids
            if support.affinities != (characters[first].affinity, characters[second].affinity):
                raise ValueError(f"Support affinity mismatch: {support.character_ids}")
            partners[first].add(second)
            partners[second].add(first)
            requirements = support.chapter_requirements
            if requirements is not None and (
                len(requirements) != 3 or sorted(requirements) != list(requirements)
                or requirements[0] < 0
            ):
                raise ValueError(f"Invalid support chapter requirements: {support.character_ids}")
        for support in self.innate_supports:
            if (len(set(support.character_ids)) != 2
                    or not set(support.character_ids) <= characters.keys()
                    or not set(support.campaigns) <= set(self.campaigns)
                    or support.critical_avoid_bonus < 0
                    or (support.critical_immunity and support.critical_avoid_bonus)
                    or (support.critical_bonus > 0) == support.critical_immunity):
                raise ValueError(f"Invalid innate support: {support.character_ids}")
        for character in self.characters:
            if character.postlude_unlock and not self.postlude_campaign:
                raise ValueError(f"Character requires an undefined postlude: {character.id}")
            if character.postlude_minimum_clears and (
                not self.postlude_uses_clears or not character.postlude_unlock
            ):
                raise ValueError(f"Invalid postlude clear requirement: {character.id}")
            if ((not character.recruitment_chapter_ids and not character.postlude_unlock)
                    or not set(character.recruitment_chapter_ids) <= chapters.keys()):
                raise ValueError(f"Invalid recruitment chapters: {character.id}")
            if set(character.support_partner_ids) != partners[character.id]:
                raise ValueError(f"Support partners do not match game supports: {character.id}")
