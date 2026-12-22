from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class UnitClass:
    """A class with its family, promotion branches and optional weapon choices."""

    id: str
    name: str
    family_id: str
    tier: str
    reclass_sets: Tuple[str, ...] = ()
    promotion_class_id: str = ""
    branching_promotion_class_ids: Tuple[str, ...] = ()
    promotion_weapon_choices: Tuple[str, ...] = ()

    @property
    def promotion_choices(self) -> Tuple[str, ...]:
        if self.promotion_class_id:
            return (self.promotion_class_id,)
        return self.branching_promotion_class_ids


@dataclass(frozen=True)
class CharacterClassProfile:
    character_id: str
    canon_class_id: str
    reclass_set: str = ""
    promotion_override: Optional[Tuple[str, ...]] = None
    reclass_class_ids: Tuple[str, ...] = ()
