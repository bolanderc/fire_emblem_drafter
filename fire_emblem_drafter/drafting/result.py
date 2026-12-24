from dataclasses import dataclass
from typing import Optional, Tuple

from ..models import Chapter, Character, InnateSupport, RouteChoice, Support


@dataclass(frozen=True)
class DraftEntry:
    """One draft slot, which may represent characters who share a slot."""

    id: str
    characters: Tuple[Character, ...]

    @property
    def name(self) -> str:
        return "/".join(character.name for character in self.characters)


@dataclass(frozen=True)
class RouteResult:
    id: str
    name: str
    compatible_choices: Tuple[RouteChoice, ...]

    @property
    def required(self) -> bool:
        return len(self.compatible_choices) == 1


@dataclass(frozen=True)
class ChapterCoverage:
    chapter: Chapter
    usable_character_ids: Tuple[str, ...]

    @property
    def covered(self) -> bool:
        return bool(self.usable_character_ids)


@dataclass(frozen=True)
class PostludeUnlock:
    character_id: str
    requirement: str


@dataclass(frozen=True)
class TowerResult:
    initial_character_ids: Tuple[str, ...]
    late_character_ids: Tuple[str, ...] = ()

    @property
    def size(self) -> int:
        return len(self.initial_character_ids)


@dataclass(frozen=True)
class ClassAssignment:
    character_id: str
    canon_class_id: str
    assigned_class_id: str
    promotion_class_id: str = ""
    earliest_reclass_chapter_id: str = ""
    intermediate_class_ids: Tuple[str, ...] = ()
    promotion_weapon_type: str = ""


@dataclass(frozen=True)
class PrologueCasualties:
    decoy_character_id: str
    additional_loss_character_ids: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ParentChoice:
    parent_ids: Tuple[str, str]
    recruitment_class_id: str
    # Every listed class is available with this parent choice in a legal plan.
    class_ids: Tuple[str, ...]
    required_chapter_ids: Tuple[str, ...] = ()
    grandparent_choices: Tuple[Tuple[str, str], ...] = ()


@dataclass(frozen=True)
class ChildParentChoices:
    character_id: str
    choices: Tuple[ParentChoice, ...]


@dataclass(frozen=True)
class PairUpClassBonus:
    class_id: str
    # Strength, Magic, Skill, Speed, Luck, Defense, Resistance, Movement.
    stats: Tuple[int, ...]


@dataclass(frozen=True)
class AwakeningDetails:
    avatar_gender: str
    parent_draft_policy: str
    required_marriages: Tuple[Tuple[str, str], ...]
    parent_choices: Tuple[ChildParentChoices, ...]
    chrom_spouse_choices: Tuple[str, ...]
    pair_up_bonuses: Tuple[PairUpClassBonus, ...]
    include_spotpass_paralogues: bool = False
    include_dlc_classes: bool = False
    randomize_classes: bool = False
    chrom_marriage_deadline: str = "story:11"


@dataclass(frozen=True)
class MarriageValidation:
    valid: bool
    reason: str = ""

    def __bool__(self) -> bool:
        return self.valid


@dataclass(frozen=True)
class FatesClassChoice:
    marriages: Tuple[Tuple[str, str], ...] = ()
    friendships: Tuple[Tuple[str, str], ...] = ()


@dataclass(frozen=True)
class FatesClassRequirements:
    character_id: str
    choices: Tuple[FatesClassChoice, ...]


@dataclass(frozen=True)
class FatesDetails:
    avatar_gender: str
    avatar_talent: str
    parent_draft_policy: str
    required_marriages: Tuple[Tuple[str, str], ...]
    required_friendships: Tuple[Tuple[str, str], ...]
    parent_choices: Tuple[ChildParentChoices, ...]
    class_requirements: Tuple[FatesClassRequirements, ...]
    pair_up_bonuses: Tuple[PairUpClassBonus, ...]
    recruitment_requirements: Tuple[Tuple[str, str], ...] = ()
    include_dlc_anna: bool = False
    excluded_character_ids: Tuple[str, ...] = ()
    include_children: bool = True
    owned_campaign_count: int = 1
    include_dlc_classes: bool = False
    include_partner_seals: bool = False
    include_friendship_seals: bool = False
    shura_choice: str = ""
    avatar_boon: str = "hp"
    avatar_bane: str = "luck"


@dataclass(frozen=True)
class ArmyAssignment:
    character_id: str
    army: str


@dataclass(frozen=True)
class ValentiaClassStep:
    class_id: str
    method: str
    minimum_level: int = 1
    unlock_act: int = 0


@dataclass(frozen=True)
class ValentiaSpell:
    class_id: str
    name: str
    learn_level: int
    # Minimum level in the next class if promoted at the earliest legal level.
    early_promotion_class_id: str = ""
    early_promotion_level: Optional[int] = None


@dataclass(frozen=True)
class ValentiaClassPath:
    character_id: str
    steps: Tuple[ValentiaClassStep, ...]
    spells: Tuple[ValentiaSpell, ...]
    branch_choices: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ValentiaDetails:
    army_assignments: Tuple[ArmyAssignment, ...]
    class_paths: Tuple[ValentiaClassPath, ...]
    recruitment_requirements: Tuple[Tuple[str, str], ...] = ()
    thabes_character_ids: Tuple[str, ...] = ()
    pitchforks_used: int = 0


@dataclass(frozen=True)
class DraftResult:
    game_id: str
    campaign: str
    include_lyn: bool
    drafted: Tuple[DraftEntry, ...]
    free: Tuple[DraftEntry, ...]
    supports: Tuple[Support, ...]
    routes: Tuple[RouteResult, ...]
    required_chapters: Tuple[Chapter, ...] = ()
    chapter_coverage: Tuple[ChapterCoverage, ...] = ()
    include_postlude: bool = False
    postlude_unlocks: Tuple[PostludeUnlock, ...] = ()
    innate_supports: Tuple[InnateSupport, ...] = ()
    tower: Optional[TowerResult] = None
    coverage_feasible: Optional[bool] = None
    class_assignments: Tuple[ClassAssignment, ...] = ()
    prologue_casualties: Optional[PrologueCasualties] = None
    awakening: Optional[AwakeningDetails] = None
    fates: Optional[FatesDetails] = None
    valentia: Optional[ValentiaDetails] = None

    @property
    def team_size(self) -> int:
        return len(self.drafted)

    @property
    def characters(self) -> Tuple[Character, ...]:
        return tuple(
            character
            for entry in self.drafted + self.free
            for character in entry.characters
        )
