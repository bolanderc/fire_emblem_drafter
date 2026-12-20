from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class Chapter:
    id: str
    number: str
    name: str
    campaign: str
    route_choice_id: Optional[str] = None
    optional: bool = False
    requirement: str = ""
    available_character_ids: Tuple[str, ...] = ()
    free_guest_character_ids: Tuple[str, ...] = ()
    requires_prelude: bool = False
    minimum_clear_difficulty: str = ""
    linked_game_ids: Tuple[str, ...] = ()
