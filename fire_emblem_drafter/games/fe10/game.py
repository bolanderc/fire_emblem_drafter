from ...models import Game, RouteChoice, RouteRestriction
from .data import CHARACTERS, CHAPTERS
from .supports import INNATE_SUPPORTS, build_supports


def _defection(character):
    return RouteRestriction(
        f"{character}-defection", f"{character.title()}'s allegiance", ("story",),
        (
            RouteChoice(f"{character}-stay", "Stay with Micaiah", "Keep the unit in Micaiah's army"),
            RouteChoice(f"{character}-early", "Defect in 3-7", "Recruit the unit into Ike's army in 3-7"),
            RouteChoice(f"{character}-late", "Defect in 3-E", "Recruit the unit into Ike's army in 3-E"),
        ),
    )


FE10 = Game(
    id="fe10",
    name="Fire Emblem: Radiant Dawn",
    campaigns=("story",),
    characters=CHARACTERS,
    chapters=CHAPTERS,
    supports=build_supports(CHARACTERS),
    route_restrictions=(_defection("jill"), _defection("zihark")),
    support_campaigns=("story",),
    innate_supports=INNATE_SUPPORTS,
)
