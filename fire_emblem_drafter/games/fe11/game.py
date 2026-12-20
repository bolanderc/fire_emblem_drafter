from ...models import Game, RouteChoice, RouteRestriction
from .classes import CLASSES
from .data import CAMPAIGNS, CHARACTERS, CHAPTERS, CLASS_PROFILES
from .supports import build_supports

FE11 = Game(
    id="fe11",
    name="Fire Emblem: Shadow Dragon",
    campaigns=CAMPAIGNS,
    characters=CHARACTERS,
    chapters=CHAPTERS,
    supports=build_supports(),
    route_restrictions=(
        RouteRestriction("arran-samson", "Altea villages", CAMPAIGNS, (
            RouteChoice("arran", "Arran", "Visit Arran's village", ("samson",)),
            RouteChoice("samson", "Samson", "Visit Samson's village", ("arran",)),
        )),
        RouteRestriction("finale", "Endgame recruit", CAMPAIGNS, (
            RouteChoice("gotoh", "Gotoh", "Skip Chapter 24x", ("nagi",)),
            RouteChoice("nagi", "Nagi", "Enter Chapter 24x without Tiki or Falchion", ("gotoh", "tiki")),
        )),
    ),
    support_campaigns=CAMPAIGNS,
    classes=CLASSES,
    class_profiles=CLASS_PROFILES,
)
