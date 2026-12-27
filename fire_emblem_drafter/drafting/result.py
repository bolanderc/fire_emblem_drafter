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
    coverage_required: bool = True
    coverage_reason: str = "story"
    scripted_free_character_ids: Tuple[str, ...] = ()

    @property
    def covered(self) -> bool:
        return bool(self.usable_character_ids or self.scripted_free_character_ids or self.coverage_reason == "exempt")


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

    @property
    def final_class_id(self) -> str:
        return self.promotion_class_id or self.assigned_class_id

    @property
    def development_class_ids(self) -> Tuple[str, ...]:
        if self.promotion_class_id:
            path = (self.canon_class_id, self.assigned_class_id, *self.intermediate_class_ids, self.promotion_class_id)
        else:
            path = (self.canon_class_id, *self.intermediate_class_ids, self.assigned_class_id)
        return tuple(dict.fromkeys(class_id for class_id in path if class_id))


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
class SkillRank:
    skill: str
    rank: str


@dataclass(frozen=True)
class SkillLearnsetEntry:
    skill: str
    rank: str
    name: str
    kind: str


@dataclass(frozen=True)
class ThreeHousesCertification:
    class_id: str
    minimum_level: int = 0
    seal: str = ""
    requirements: Tuple[SkillRank, ...] = ()
    prerequisite_class_id: str = ""
    unlock_chapter: int = 0
    professor_rank: str = ""
    requirement: str = ""


@dataclass(frozen=True)
class ThreeHousesClassPath:
    character_id: str
    recruitment_class_id: str
    final_class_id: str
    certifications: Tuple[ThreeHousesCertification, ...]
    skill_targets: Tuple[SkillRank, ...]
    strengths: Tuple[str, ...]
    weaknesses: Tuple[str, ...]
    budding_talent: str
    budding_reward: str
    learnset: Tuple[SkillLearnsetEntry, ...]
    magic_available: bool = False
    class_combat_arts: Tuple[str, ...] = ()
    fixed_skill_ranks: Tuple[SkillRank, ...] = ()
    base_skill_ranks: Tuple[SkillRank, ...] = ()
    magic_uses: str = "none"
    class_spells: Tuple[str, ...] = ()
    adjutant_type: str = "attack"


@dataclass(frozen=True)
class RecruitmentThreshold:
    support_rank: str
    stat_value: int
    skill_rank: str = ""
    automatic_offer: bool = False
    earliest_chapter: int = 0
    latest_chapter: int = 0


@dataclass(frozen=True)
class ThreeHousesRecruitment:
    character_id: str
    earliest_chapter: int
    latest_chapter: int
    method: str
    stat: str = ""
    skill: str = ""
    thresholds: Tuple[RecruitmentThreshold, ...] = ()
    requirements: Tuple[str, ...] = ()
    alternate_chapter: Optional[int] = None
    return_chapter: Optional[int] = None
    recruitment_classes: Tuple[Tuple[int, int, str], ...] = ()


@dataclass(frozen=True)
class ThreeHousesParalogue:
    chapter_id: str
    earliest_chapter: int
    latest_chapter: int
    required_recruits: Tuple[str, ...] = ()
    either_recruit: bool = False
    required: bool = False
    prerequisite: str = ""
    unlocked_by_team: bool = False
    additional_recruit_ids: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ThreeHousesDetails:
    avatar_gender: str
    recruitments: Tuple[ThreeHousesRecruitment, ...]
    class_paths: Tuple[ThreeHousesClassPath, ...]
    paralogues: Tuple[ThreeHousesParalogue, ...]
    s_support_character_ids: Tuple[str, ...] = ()
    dancer_character_id: str = ""
    route_requirements: Tuple[str, ...] = ()


@dataclass(frozen=True)
class EngageRecruitment:
    character_id: str
    join_chapter_id: str
    first_story_chapter: int
    requirement: str
    starting_class_id: str


@dataclass(frozen=True)
class EngageEmblem:
    emblem_id: str
    name: str
    character_id: str
    dlc: bool
    availability_windows: Tuple[Tuple[int, int], ...]
    usable_story_chapters: Tuple[int, ...]
    training_windows: Tuple[Tuple[int, int], ...]
    proficiency_bond_levels: Tuple[Tuple[str, int], ...]
    acquisition_paralogue_id: str = ""
    bond_cap_paralogue_id: str = ""


@dataclass(frozen=True)
class EngageScriptedPairing:
    chapter: int
    emblem_id: str
    character_id: str
    requirement: str = ""


@dataclass(frozen=True)
class EngageProficiency:
    weapon_type: str
    emblem_id: str
    bond_level: int
    first_training_chapter: int


@dataclass(frozen=True)
class EngageClassStep:
    class_id: str
    seal: str
    minimum_level: int
    earliest_chapter: int
    proficiencies: Tuple[str, ...]


@dataclass(frozen=True)
class EngageClassPath:
    character_id: str
    recruitment_class_id: str
    final_class_id: str
    initial_proficiencies: Tuple[str, ...]
    learned_proficiencies: Tuple[EngageProficiency, ...]
    steps: Tuple[EngageClassStep, ...]
    weapon_ranks: Tuple[Tuple[str, str], ...]
    unit_type: str


@dataclass(frozen=True)
class EngageUnlock:
    chapter_id: str
    earliest_chapter: int
    requirement: str
    required: bool = False
    unavailable_emblem_id: str = ""


@dataclass(frozen=True)
class EngageDetails:
    recruitments: Tuple[EngageRecruitment, ...]
    emblems: Tuple[EngageEmblem, ...]
    scripted_pairings: Tuple[EngageScriptedPairing, ...]
    class_paths: Tuple[EngageClassPath, ...]
    unlocks: Tuple[EngageUnlock, ...]
    pact_ring_character_ids: Tuple[str, ...]
    engage_plus_chapter: int = 23
    xenologue_cleared_after_chapter: Optional[int] = None
    chapter_22_rule: str = "Base Emblems are collected in battle as Dark Emblems; permanent loadouts resume in Chapter 23."


@dataclass(frozen=True)
class FortuneItemRequirement:
    item_id: str
    quantity: int
    locations: Tuple[str, ...] = ()
    conditional: bool = False


@dataclass(frozen=True)
class FortuneRecruitment:
    character_id: str
    method: str
    first_contact_chapter: int
    first_contact_date: str
    earliest_recruitment_chapter: int
    earliest_recruitment_date: str
    planned_chapter: int
    planned_date: str
    deadline: str
    renown_level: int = 0
    support_level: int = 0
    gold: int = 0
    items: Tuple[FortuneItemRequirement, ...] = ()
    quest_ids: Tuple[str, ...] = ()
    dialogue_choices: Tuple[str, ...] = ()
    requirement: str = ""
    date_precision: str = "chapter"
    quest_deadlines: Tuple[Tuple[str, str], ...] = ()
    quest_acceptance_windows: Tuple[Tuple[str, str, str], ...] = ()


@dataclass(frozen=True)
class FortuneClassStep:
    class_id: str
    recommended_level: int
    requirements: Tuple[SkillRank, ...]
    certification_item: str
    earliest_chapter: int
    planned_chapter: int
    gold: int = 0
    quest_ids: Tuple[str, ...] = ()


@dataclass(frozen=True)
class FortuneClassPath:
    character_id: str
    recruitment_class_id: str
    final_class_id: str
    role: str
    support_type: str
    steps: Tuple[FortuneClassStep, ...]
    skill_targets: Tuple[SkillRank, ...]
    strengths: Tuple[str, ...] = ()
    weaknesses: Tuple[str, ...] = ()
    learnset: Tuple[SkillLearnsetEntry, ...] = ()
    weapon_types: Tuple[str, ...] = ()
    source_campaigns: Tuple[str, ...] = ()


@dataclass(frozen=True)
class FortuneScheduleAction:
    chapter: int
    turn: int
    date: str
    action: str
    character_ids: Tuple[str, ...] = ()
    location: str = ""
    gold_delta: int = 0
    renown_delta: int = 0
    item_deltas: Tuple[Tuple[str, int], ...] = ()
    support_deltas: Tuple[Tuple[str, int], ...] = ()
    turns_used: int = 0
    conditional: bool = False
    relief_delta: int = 0


@dataclass(frozen=True)
class FortuneBudget:
    schedule: Tuple[FortuneScheduleAction, ...]
    gold_remaining: int
    renown_points: int
    inventory: Tuple[Tuple[str, int], ...]
    chapter_turns: Tuple[Tuple[int, int, int], ...]
    completed_quest_ids: Tuple[str, ...] = ()
    conditional_requirements: Tuple[str, ...] = ()
    verified: bool = True
    quest_completion_chapters: Tuple[Tuple[str, int], ...] = ()
    relief_points: int = 0


@dataclass(frozen=True)
class FortuneDetails:
    recruitments: Tuple[FortuneRecruitment, ...]
    class_paths: Tuple[FortuneClassPath, ...]
    budget: FortuneBudget
    avatar_gender: str
    completed_routes: Tuple[str, ...] = ()
    support_partners: Tuple[Tuple[str, Tuple[str, ...]], ...] = ()
    required_quest_ids: Tuple[str, ...] = ()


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
    three_houses: Optional[ThreeHousesDetails] = None
    engage: Optional[EngageDetails] = None
    fortunes_weave: Optional[FortuneDetails] = None
    retainer_ids: Tuple[str, ...] = ()
    eligible_support_partners: Tuple[Tuple[str, Tuple[str, ...]], ...] = ()
    required_support_character_ids: Tuple[str, ...] = ()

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
