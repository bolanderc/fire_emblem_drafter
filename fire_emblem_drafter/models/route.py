from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class RouteChoice:
    id: str
    name: str
    requirement: str
    excluded_character_ids: Tuple[str, ...] = ()


@dataclass(frozen=True)
class RouteRestriction:
    id: str
    name: str
    campaigns: Tuple[str, ...]
    choices: Tuple[RouteChoice, ...]
