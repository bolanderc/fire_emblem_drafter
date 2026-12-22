from ...models import Game
from .chapters import CHAPTERS, POSTLUDE_CAMPAIGN
from .characters import CHARACTERS
from .classes import CLASSES, CLASS_PROFILES
from .supports import build_supports


FE8 = Game(
    id="fe8",
    name="Fire Emblem: The Sacred Stones",
    campaigns=("eirika", "ephraim", POSTLUDE_CAMPAIGN),
    characters=CHARACTERS,
    chapters=CHAPTERS,
    supports=build_supports(CHARACTERS),
    support_campaigns=("eirika", "ephraim", POSTLUDE_CAMPAIGN),
    postlude_campaign=POSTLUDE_CAMPAIGN,
    classes=CLASSES,
    class_profiles=CLASS_PROFILES,
)
