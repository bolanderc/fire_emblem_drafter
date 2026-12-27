from dataclasses import dataclass, field, fields
from functools import wraps
from typing import TYPE_CHECKING, Mapping, Optional, Tuple, Union

from ..models import Game

if TYPE_CHECKING:
    from .result import DraftResult


@dataclass(frozen=True)
class BaseDraftOptions:
    """Settings shared by every game."""

    campaign: str
    team_size: int
    require_lords: bool = False
    lords_count_toward_size: bool = True
    required_characters: Tuple[str, ...] = ()
    excluded_characters: Tuple[str, ...] = ()
    route_choices: Mapping[str, str] = field(default_factory=dict)
    seed: Optional[int] = None
    require_chapter_coverage: bool = True
    campaign_pool: Optional[Tuple[str, ...]] = None
    require_retainers: bool = False
    require_recruit_supports: bool = False
    coverage_scope: str = "required"
    randomize_classes: bool = False


@dataclass(frozen=True)
class FE7Options(BaseDraftOptions):
    include_lyn: bool = False


@dataclass(frozen=True)
class FE8Options(BaseDraftOptions):
    include_postlude: bool = False
    both_routes_cleared: bool = False


@dataclass(frozen=True)
class FE9Options(BaseDraftOptions):
    include_postlude: bool = False
    completed_story_clears: int = 1
    difficulty: str = "normal"
    linked_gba_games: Tuple[str, ...] = ()


@dataclass(frozen=True)
class FE10Options(BaseDraftOptions):
    lord_scope: str = "commanders"
    include_tower: bool = False
    tower_size: Optional[int] = None
    new_game_plus: bool = False
    transferred_a_supports: Tuple[Tuple[str, str], ...] = ()


@dataclass(frozen=True)
class FE11Options(BaseDraftOptions):
    include_gaidens: bool = False


@dataclass(frozen=True)
class FE13Options(BaseDraftOptions):
    include_children: bool = True
    avatar_gender: str = "random"
    parent_draft_policy: str = "any"
    required_marriages: Tuple[Tuple[str, str], ...] = ()
    include_spotpass_paralogues: bool = False
    include_dlc_classes: bool = False


@dataclass(frozen=True)
class FE14Options(BaseDraftOptions):
    include_children: bool = True
    avatar_gender: str = "random"
    avatar_talent: str = "random"
    lord_scope: str = "corrin"
    parent_draft_policy: str = "any"
    required_marriages: Tuple[Tuple[str, str], ...] = ()
    required_friendships: Tuple[Tuple[str, str], ...] = ()
    include_partner_seals: bool = False
    include_friendship_seals: bool = False
    owned_campaign_count: int = 1
    include_dlc_classes: bool = False
    include_dlc_anna: bool = False
    avatar_boon: str = "random"
    avatar_bane: str = "random"


@dataclass(frozen=True)
class FE15Options(BaseDraftOptions):
    alm_team_size: Optional[int] = None
    celica_team_size: Optional[int] = None
    include_postlude: bool = False
    thabes_size: Optional[int] = None
    pitchfork_count: int = 0
    allow_dread_fighter_loop: bool = False
    include_overclasses: bool = False
    include_dlc_supports: bool = False


@dataclass(frozen=True)
class FE16Options(BaseDraftOptions):
    avatar_gender: str = "random"
    randomize_dancer: bool = False
    dancer_character_id: Optional[str] = None
    include_ashen_wolves: bool = False
    include_dlc_anna: bool = False
    include_dlc_classes: bool = False
    cindered_shadows_cleared_chapters: int = 7


@dataclass(frozen=True)
class FE17Options(BaseDraftOptions):
    randomize_emblems: bool = False
    include_dlc_emblems: bool = False
    include_xenologue_recruits: bool = False
    include_xenologue_classes: bool = False
    xenologue_cleared_after_chapter: int = 6


@dataclass(frozen=True)
class FE18Options(BaseDraftOptions):
    require_auto_recruits: bool = False
    include_limited_classes: bool = False
    fresh_start: bool = False
    avatar_gender: str = "random"
    starting_gold: int = 0
    starting_inventory: Mapping[str, int] = field(default_factory=dict)
    starting_support_points: Mapping[str, int] = field(default_factory=dict)
    starting_renown_points: int = 0
    completed_quests: Optional[Tuple[str, ...]] = None
    completed_routes: Optional[Tuple[str, ...]] = None
    prior_recruits: Optional[Mapping[str, Tuple[str, ...]]] = None
    prior_drafts: Tuple["DraftResult", ...] = ()
    item_purchase_discount: int = 0
    dining_discount: int = 0
    anna_shop_cleared: bool = False


@dataclass(frozen=True)
class DraftOptions:
    """Compatibility options accepted by all games, with the original field order."""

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
    campaign_pool: Optional[Tuple[str, ...]] = None
    require_retainers: bool = False
    require_recruit_supports: bool = False
    coverage_scope: str = "required"


_GAME_OPTIONS = {
    "fe7": FE7Options,
    "fe8": FE8Options,
    "fe9": FE9Options,
    "fe10": FE10Options,
    "fe11": FE11Options,
    "fe13": FE13Options,
    "fe14": FE14Options,
    "fe15": FE15Options,
    "fe16": FE16Options,
    "fe17": FE17Options,
    "fe18": FE18Options,
}

_PREVIOUS_EXTRAS = {
    FE7Options: ("include_lyn",),
    FE8Options: ("include_postlude", "randomize_classes", "both_routes_cleared"),
    FE9Options: ("include_postlude", "completed_story_clears", "difficulty", "linked_gba_games", "randomize_classes"),
    FE10Options: ("lord_scope", "include_tower", "tower_size", "new_game_plus", "transferred_a_supports"),
    FE11Options: ("randomize_classes", "include_gaidens"),
    FE13Options: ("include_children", "avatar_gender", "parent_draft_policy", "required_marriages",
                  "randomize_classes", "include_spotpass_paralogues", "include_dlc_classes"),
    FE14Options: ("include_children", "avatar_gender", "avatar_talent", "lord_scope", "parent_draft_policy",
                  "required_marriages", "required_friendships", "randomize_classes", "include_partner_seals",
                  "include_friendship_seals", "owned_campaign_count", "include_dlc_classes", "include_dlc_anna",
                  "avatar_boon", "avatar_bane"),
    FE15Options: ("alm_team_size", "celica_team_size", "include_postlude", "thabes_size", "randomize_classes",
                  "pitchfork_count", "allow_dread_fighter_loop", "include_overclasses", "include_dlc_supports"),
    FE16Options: ("campaign_pool", "avatar_gender", "randomize_classes", "randomize_dancer", "dancer_character_id",
                  "include_ashen_wolves", "include_dlc_anna", "include_dlc_classes", "cindered_shadows_cleared_chapters"),
    FE17Options: ("randomize_emblems", "randomize_classes", "include_dlc_emblems", "include_xenologue_recruits",
                  "include_xenologue_classes", "xenologue_cleared_after_chapter"),
    FE18Options: ("campaign_pool", "require_auto_recruits", "require_recruit_supports", "randomize_classes",
                  "include_limited_classes", "fresh_start", "avatar_gender", "starting_gold", "starting_inventory",
                  "starting_support_points", "starting_renown_points", "completed_quests", "completed_routes",
                  "prior_recruits", "prior_drafts"),
}


def _preserve_positional_options(option_type, extras):
    previous = tuple(item.name for item in fields(BaseDraftOptions))[:9] + extras
    original = option_type.__init__

    @wraps(original)
    def initialize(self, *args, **kwargs):
        if len(args) > len(previous):
            raise TypeError("New option fields must be provided by keyword")
        for name, value in zip(previous, args):
            if name in kwargs:
                raise TypeError(f"Multiple values for option {name}")
            kwargs[name] = value
        original(self, **kwargs)

    option_type.__init__ = initialize


for _option_type, _extras in _PREVIOUS_EXTRAS.items():
    _preserve_positional_options(_option_type, _extras)


DraftOptionsInput = Union[BaseDraftOptions, DraftOptions]


def normalize_options(game: Game, options: DraftOptionsInput) -> DraftOptionsInput:
    """Validate the shared input and adapt legacy calls at the API boundary."""
    if options.campaign not in game.campaigns and options.campaign != "random":
        raise ValueError(f"Unknown campaign: {options.campaign}")
    if isinstance(options.team_size, bool) or not isinstance(options.team_size, int) or options.team_size < 0:
        raise ValueError("Team size must be a nonnegative integer")

    if options.coverage_scope not in ("required", "story", "reachable"):
        raise ValueError("coverage_scope must be required, story or reachable")
    if options.campaign_pool is not None:
        pool = options.campaign_pool
        if options.campaign != "random" or not pool or len(set(pool)) != len(pool) or not set(pool) <= set(game.campaigns):
            raise ValueError("campaign_pool requires random and distinct supported campaigns")
    if options.randomize_classes and game.id not in ("fe8", "fe9", "fe11", "fe13", "fe14", "fe15", "fe16", "fe17", "fe18"):
        raise ValueError("Class randomization is unavailable for this game")
    target = _GAME_OPTIONS.get(game.id, BaseDraftOptions)
    legacy = isinstance(options, DraftOptions)
    if legacy:
        _validate_legacy_options(game, options)
    elif type(options) is not BaseDraftOptions and (
        not isinstance(options, target)
        or (game.id not in _GAME_OPTIONS and isinstance(options, tuple(_GAME_OPTIONS.values())))
    ):
        raise ValueError(f"{type(options).__name__} cannot be used with {game.name}; expected {target.__name__}")

    if getattr(options, "include_lyn", False) and (
        not game.prelude_campaign or options.campaign == game.prelude_campaign
    ):
        raise ValueError("A prelude requires a supported main campaign")
    if getattr(options, "include_postlude", False) and not game.postlude_campaign:
        raise ValueError("This game has no supported postlude")

    if legacy:
        if game.id not in _GAME_OPTIONS:
            # Custom games may use the legacy campaign and clear settings.
            return options
        typed = {item.name: getattr(options, item.name) for item in fields(target)
                 if hasattr(options, item.name)}
        if target is FE14Options and typed.get("lord_scope") == "commanders":
            typed["lord_scope"] = "corrin"
        return target(**typed)
    if type(options) is BaseDraftOptions:
        return target(**{item.name: getattr(options, item.name) for item in fields(BaseDraftOptions)})
    return options


def _validate_legacy_options(game: Game, options: DraftOptions) -> None:
    """Preserve the previous API's game-specific validation before conversion."""
    if options.both_routes_cleared and game.id != "fe8":
        raise ValueError("Both-routes-cleared options require FE8")
    radiant_dawn_options = (options.include_tower or options.tower_size is not None
                            or options.new_game_plus or options.transferred_a_supports
                            or options.lord_scope != "commanders")
    if game.id == "fe11":
        if options.include_lyn or options.include_postlude or radiant_dawn_options:
            raise ValueError("These campaign options are unavailable in Shadow Dragon")
        return
    if options.include_gaidens:
        raise ValueError("Shadow Dragon options require FE11")
    if options.randomize_classes and game.id not in ("fe8", "fe9", "fe13", "fe14", "fe15", "fe16", "fe17", "fe18"):
        raise ValueError("Class randomization requires FE8, FE9, FE11, FE13, FE14, FE15, FE16, FE17 or FE18")
    if game.id == "fe10":
        if options.include_lyn or options.include_postlude:
            raise ValueError("Radiant Dawn has one story campaign and no prelude or postlude")
        return
    if radiant_dawn_options:
        raise ValueError("Radiant Dawn options require FE10")
