from dataclasses import dataclass
from typing import Tuple

from .chapter import Chapter
from .character import Character
from .route import RouteRestriction
from .support import Support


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
        for character in self.characters:
            if not character.recruitment_chapter_ids or not set(character.recruitment_chapter_ids) <= chapters.keys():
                raise ValueError(f"Invalid recruitment chapters: {character.id}")
            if set(character.support_partner_ids) != partners[character.id]:
                raise ValueError(f"Support partners do not match game supports: {character.id}")
