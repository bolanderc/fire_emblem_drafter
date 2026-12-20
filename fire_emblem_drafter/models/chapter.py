from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Chapter:
    id: str
    number: str
    name: str
    campaign: str
    route_choice_id: Optional[str] = None
    optional: bool = False
    requirement: str = ""
