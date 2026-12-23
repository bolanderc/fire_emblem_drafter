from ...models import Character, Game, RouteChoice, RouteRestriction
from .chapters import CASTLE_RECRUITS, CHAPTERS, chapter_id
from .classes import CLASSES, CLASS_PROFILES
from .data import CAMPAIGNS, CHILDREN, FIXED_PARENT, NAMES, RECRUITMENT, ROYALS
from .supports import catalog_supports


SUPPORTS = catalog_supports()
SHURA = RouteRestriction("shura", "Shura's fate", ("conquest",), (
    RouteChoice("spare", "Spare Shura", "Spare Shura after Chapter 16"),
    RouteChoice("kill", "Execute Shura", "Execute Shura after Chapter 16", ("shura",)),
))


def build_characters():
    partners = {unit: set() for unit in NAMES}
    for support in SUPPORTS:
        first, second = support.character_ids
        partners[first].add(second)
        partners[second].add(first)
    characters = []
    for unit, name in NAMES.items():
        recruitment = tuple(chapter_id(campaign, RECRUITMENT[campaign][unit].rstrip("~"))
                            for campaign in CAMPAIGNS if unit in RECRUITMENT[campaign])
        requirement = CASTLE_RECRUITS.get(unit, "")
        if unit in CHILDREN:
            requirement = f"Marry {NAMES[FIXED_PARENT[unit]]} to a compatible spouse and complete the paralogue"
        characters.append(Character(unit, name, "", recruitment, tuple(sorted(partners[unit])),
                                    unit in ROYALS, recruitment_requirement=requirement))
    return tuple(characters)


FE14 = Game("fe14", "Fire Emblem Fates", CAMPAIGNS, build_characters(), CHAPTERS, SUPPORTS,
            route_restrictions=(SHURA,), support_campaigns=CAMPAIGNS,
            classes=CLASSES, class_profiles=CLASS_PROFILES)
