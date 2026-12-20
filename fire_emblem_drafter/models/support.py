from dataclasses import dataclass
from typing import Tuple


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

    def bonus(self, rank: str) -> SupportBonus:
        rank = rank.upper()
        if rank not in ("C", "B", "A"):
            raise ValueError("Support rank must be C, B or A")
        return self.bonuses[("C", "B", "A").index(rank)]
