from ...models import Game, RouteChoice, RouteRestriction
from .chapters import CHAPTERS
from .characters import CHARACTERS
from .supports import build_supports

MAIN_CAMPAIGNS = ("eliwood", "hector")

ROUTE_RESTRICTIONS = (
    RouteRestriction(
        id="four-fanged-offense",
        name="Four-Fanged Offense",
        campaigns=MAIN_CAMPAIGNS,
        choices=(
            RouteChoice("linus", "Linus", "Train the three lords to at least 50 combined levels.", ("wallace",)),
            RouteChoice("lloyd", "Lloyd", "Keep the three lords below 50 combined levels.", ("geitz",)),
        ),
    ),
    RouteRestriction(
        id="pale-flower-of-darkness",
        name="Pale Flower of Darkness",
        campaigns=MAIN_CAMPAIGNS,
        choices=(
            RouteChoice("kenneth", "Kenneth", "Earn at least as much main-story EXP with Erk, Serra, Priscilla and Lucius as with Dorcas, Bartre, Guy and Raven."),
            RouteChoice("jerme", "Jerme", "Earn more main-story EXP with Dorcas, Bartre, Guy and Raven than with Erk, Serra, Priscilla and Lucius."),
        ),
    ),
    RouteRestriction(
        id="pale-flower-recruit",
        name="Pale Flower of Darkness recruit",
        campaigns=MAIN_CAMPAIGNS,
        choices=(
            RouteChoice("karel", "Karel", "By the end of turn 9, defeat at least two of the three qualifying promoted enemies on Kenneth's map or open at least four doors on Jerme's map. Then speak to Karel with the main lord or Lyn.", ("harken",)),
            RouteChoice("harken", "Harken", "By the end of turn 9, defeat fewer than two of the three qualifying promoted enemies on Kenneth's map or open fewer than four doors on Jerme's map. Then speak to Harken with a compatible recruiter.", ("karel",)),
        ),
    ),
)

FE7 = Game(
    id="fe7",
    name="Fire Emblem: The Blazing Blade",
    campaigns=("lyn", *MAIN_CAMPAIGNS),
    characters=CHARACTERS,
    chapters=CHAPTERS,
    supports=build_supports(CHARACTERS),
    route_restrictions=ROUTE_RESTRICTIONS,
    support_campaigns=MAIN_CAMPAIGNS,
    prelude_campaign="lyn",
)
