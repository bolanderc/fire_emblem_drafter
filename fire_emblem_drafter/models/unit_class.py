from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class UnitClass:
    """A class, its shared capacity family and standard promotion."""

    id: str
    name: str
    family_id: str
    tier: str
    reclass_sets: Tuple[str, ...] = ()
    promotion_class_id: str = ""


@dataclass(frozen=True)
class CharacterClassProfile:
    character_id: str
    canon_class_id: str
    reclass_set: str = ""
