from ...models import Game, RouteChoice, RouteRestriction
from .chapters import CHAPTERS, POSTLUDE_CAMPAIGN
from .characters import CHARACTERS
from .classes import CLASSES, CLASS_PROFILES
from .supports import INNATE_SUPPORTS, build_supports

_CAMPAIGNS = ("story", POSTLUDE_CAMPAIGN)

FE9 = Game(
    id="fe9",
    name="Fire Emblem: Path of Radiance",
    campaigns=_CAMPAIGNS,
    characters=CHARACTERS,
    chapters=CHAPTERS,
    supports=build_supports(CHARACTERS),
    route_restrictions=(
        RouteRestriction("black-knight", "Black Knight", _CAMPAIGNS, (
            RouteChoice("ena", "Ena", "Do not defeat the Black Knight", ("nasir",)),
            RouteChoice("nasir", "Nasir", "Defeat the Black Knight", ("ena",)),
        )),
        RouteRestriction("royal-laguz", "Royal laguz", _CAMPAIGNS, (
            RouteChoice("tibarn", "Tibarn", "Choose Tibarn in Endgame", ("naesala", "giffca")),
            RouteChoice("naesala", "Naesala", "Choose Naesala in Endgame", ("tibarn", "giffca")),
            RouteChoice("giffca", "Giffca", "Choose Giffca in Endgame", ("tibarn", "naesala")),
        )),
    ),
    support_campaigns=_CAMPAIGNS,
    postlude_campaign=POSTLUDE_CAMPAIGN,
    postlude_uses_clears=True,
    innate_supports=INNATE_SUPPORTS,
    classes=CLASSES,
    class_profiles=CLASS_PROFILES,
)
