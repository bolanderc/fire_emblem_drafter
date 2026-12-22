from dataclasses import dataclass, field
from typing import Mapping, Optional, Tuple


@dataclass(frozen=True)
class DraftOptions:
    campaign: str
    team_size: int
    include_lyn: bool = False
    require_lords: bool = False
    lords_count_toward_size: bool = True
    required_characters: Tuple[str, ...] = ()
    excluded_characters: Tuple[str, ...] = ()
    route_choices: Mapping[str, str] = field(default_factory=dict)
    seed: Optional[int] = None
    require_chapter_coverage: bool = True
    include_postlude: bool = False
    completed_story_clears: int = 1
    difficulty: str = "normal"
    linked_gba_games: Tuple[str, ...] = ()
    lord_scope: str = "commanders"
    include_tower: bool = False
    tower_size: Optional[int] = None
    new_game_plus: bool = False
    transferred_a_supports: Tuple[Tuple[str, str], ...] = ()
    randomize_classes: bool = False
    include_gaidens: bool = False
    both_routes_cleared: bool = False
