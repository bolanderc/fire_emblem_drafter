"""Fire Emblem team drafting."""

from .drafting import ChapterCoverage, DraftEntry, DraftOptions, DraftResult, PostludeUnlock, RouteResult, TowerResult, draft
from .games.fe7 import FE7
from .games.fe8 import FE8
from .games.fe9 import FE9
from .games.fe10 import FE10
from .games.fe11 import FE11
from .games.fe13 import FE13
from .games.fe14 import FE14
from .games.fe14.drafting import validate_fates_relationships
from .games.fe14.supports import FatesSupport, FatesBonusChoice
from .games.fe13.drafting import validate_awakening_marriages
from .games.fe13.classes import pair_up_bonus
from .games.fe13.supports import dual_support_bonus
from .drafting import ClassAssignment, PrologueCasualties
from .drafting import BaseDraftOptions, FE7Options, FE8Options, FE9Options, FE10Options, FE11Options
from .drafting import FE13Options, AwakeningDetails, ChildParentChoices, ParentChoice, PairUpClassBonus, MarriageValidation
from .models import UnitClass, CharacterClassProfile
from .models import AwakeningSupport, InnateSupport
from .drafting.options import FE14Options
from .drafting.result import FatesDetails, FatesClassChoice, FatesClassRequirements
from .games.fe15 import FE15
from .games.fe15.supports import ValentiaSupport
from .drafting import FE15Options, ArmyAssignment, ValentiaClassPath, ValentiaClassStep, ValentiaDetails, ValentiaSpell
from .games.fe16 import FE16
from .games.fe16.supports import ThreeHousesSupport, ThreeHousesSupportRank, ThreeHousesAdjutantBonus
from .drafting import (FE16Options, SkillRank, SkillLearnsetEntry, ThreeHousesCertification, ThreeHousesClassPath,
                       ThreeHousesDetails, ThreeHousesRecruitment, ThreeHousesParalogue, RecruitmentThreshold)

__all__ = ["draft", "DraftEntry", "DraftOptions", "DraftResult", "RouteResult", "ChapterCoverage", "PostludeUnlock", "TowerResult", "InnateSupport", "FE7", "FE8", "FE9", "FE10", "FE11", "ClassAssignment", "PrologueCasualties", "UnitClass", "CharacterClassProfile", "BaseDraftOptions", "FE7Options", "FE8Options", "FE9Options", "FE10Options", "FE11Options"]
__all__ += ["FE13", "FE13Options", "AwakeningDetails", "ChildParentChoices", "ParentChoice", "PairUpClassBonus",
            "MarriageValidation", "AwakeningSupport", "validate_awakening_marriages", "pair_up_bonus", "dual_support_bonus"]
__all__ += ["FE14", "FE14Options", "FatesDetails", "FatesClassChoice", "FatesClassRequirements",
            "FatesSupport", "FatesBonusChoice", "validate_fates_relationships"]
__all__ += ["FE15", "FE15Options", "ValentiaSupport", "ArmyAssignment", "ValentiaClassPath", "ValentiaClassStep",
            "ValentiaDetails", "ValentiaSpell"]
__all__ += ["FE16", "FE16Options", "SkillRank", "SkillLearnsetEntry", "ThreeHousesCertification", "ThreeHousesClassPath",
            "ThreeHousesDetails", "ThreeHousesRecruitment", "ThreeHousesParalogue", "RecruitmentThreshold",
            "ThreeHousesSupport", "ThreeHousesSupportRank", "ThreeHousesAdjutantBonus"]

from .games.fe17 import FE17, EngageSupport
from .drafting import (FE17Options, EngageDetails, EngageRecruitment, EngageEmblem, EngageScriptedPairing,
                       EngageProficiency, EngageClassStep, EngageClassPath, EngageUnlock)

__all__ += ["FE17", "FE17Options", "EngageSupport", "EngageDetails", "EngageRecruitment", "EngageEmblem",
            "EngageScriptedPairing", "EngageProficiency", "EngageClassStep", "EngageClassPath", "EngageUnlock"]

from .games.fe18 import FE18, FortuneSupport
from .drafting import (FE18Options, FortuneDetails, FortuneRecruitment, FortuneItemRequirement, FortuneClassStep,
                       FortuneClassPath, FortuneBudget, FortuneScheduleAction)

__all__ += ["FE18", "FE18Options", "FortuneSupport", "FortuneDetails", "FortuneRecruitment", "FortuneItemRequirement",
            "FortuneClassStep", "FortuneClassPath", "FortuneBudget", "FortuneScheduleAction"]

from .drafting import DraftSearchExhausted
__all__ += ["DraftSearchExhausted"]
