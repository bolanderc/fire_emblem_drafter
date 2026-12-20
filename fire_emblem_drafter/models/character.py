from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Character:
    id: str
    name: str
    affinity: str
    recruitment_chapter_ids: Tuple[str, ...]
    support_partner_ids: Tuple[str, ...] = ()
    is_lord: bool = False
    free: bool = False
    draft_slot_id: str = ""
    postlude_unlock: str = ""
    postlude_minimum_clears: int = 0
    recruitment_requirement: str = ""

    @property
    def slot_id(self) -> str:
        return self.draft_slot_id or self.id
