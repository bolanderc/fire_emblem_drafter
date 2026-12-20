from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class SupportBonus:
    attack: int = 0
    defense: int = 0
    hit: int = 0
    avoid: int = 0
    critical: int = 0
    critical_avoid: int = 0


@dataclass(frozen=True)
class Support:
    character_ids: Tuple[str, str]
    affinities: Tuple[str, str]
    bonuses: Tuple[SupportBonus, SupportBonus, SupportBonus]
    starting_rank: str = ""
    chapter_requirements: Optional[Tuple[int, int, int]] = None
    directional: bool = False
    starting_points: int = 0
    maximum_rank: str = ""

    def bonus(self, rank: str) -> SupportBonus:
        rank = rank.upper()
        if rank not in ("C", "B", "A"):
            raise ValueError("Support rank must be C, B or A")
        return self.bonuses[("C", "B", "A").index(rank)]


@dataclass(frozen=True)
class InnateSupport:
    """Adjacent-unit bonus; immunity is granted by the first unit to the second."""

    character_ids: Tuple[str, str]
    critical_bonus: int = 0
    critical_immunity: bool = False
    campaigns: Tuple[str, ...] = ()
    critical_avoid_bonus: int = 0
