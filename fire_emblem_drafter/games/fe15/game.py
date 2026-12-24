from ...models import Chapter, Character, Game, RouteChoice, RouteRestriction
from .classes import CLASSES, CLASS_PROFILES
from .data import FLEXIBLE, JOIN_MAPS, LORDS, MAP_INDEX, MAPS, UNIT_IDS, UNITS
from .supports import catalog_supports


CAMPAIGNS = ("story", "act6")
SUPPORTS = catalog_supports()
RESTRICTIONS = (
    RouteRestriction("desert", "Desert recruitment", CAMPAIGNS, (
        RouteChoice("recruit-sonya", "Recruit Sonya", "Defeat Deen in Northern Desert", ("deen",)),
        RouteChoice("recruit-deen", "Recruit Deen", "Defeat Sonya in Southern Desert", ("sonya",)),
    )),
) + tuple(RouteRestriction(f"{unit}-army", f"{unit.title()}'s army", CAMPAIGNS, (
    RouteChoice(f"{unit}-alm", "Alm", f"Recruit {unit.title()} in Act 1"),
    RouteChoice(f"{unit}-celica", "Celica", f"Leave {unit.title()} in Ram; recruit with Celica at the end of Act 2"),
)) for unit in FLEXIBLE)


def availability(chapter_id, army, armies, eligible):
    if army == "tutorial":
        return ()
    if army == "merged":
        return tuple(unit for unit in UNIT_IDS if unit in eligible)
    if army == "solo":
        return tuple(unit for unit in ("alm",) if unit in eligible)
    if army == "castle":
        return tuple(unit for unit in ("celica", "saber") if unit in eligible)
    present = []
    for name, _, _, first_map, _ in UNITS:
        unit = name.lower()
        if unit not in eligible or armies[unit] != army:
            continue
        if unit in FLEXIBLE and army == "celica":
            first_map = "3:zofian-coast"
        if MAP_INDEX[first_map] <= MAP_INDEX[chapter_id]:
            present.append(unit)
    return tuple(present)


def chapters(armies, eligible):
    return tuple(Chapter(chapter_id, chapter_id.split(":")[0], name,
                         "act6" if chapter_id.startswith("6:") else "story",
                         optional=optional, available_character_ids=availability(chapter_id, army, armies, eligible),
                         free_guest_character_ids=("mycen", "alm", "celica") if chapter_id == "0:tutorial"
                         else ("conrad",) if army == "castle" else ())
                 for chapter_id, name, army, optional in MAPS)


def build_characters():
    partners = {unit: set() for unit in UNIT_IDS}
    for support in SUPPORTS:
        first, second = support.character_ids
        partners[first].add(second)
        partners[second].add(first)
    return tuple(Character(name.lower(), name, "", (JOIN_MAPS.get(name.lower(), first),) + (("2:zofia-castle",) if name.lower() in FLEXIBLE else ()),
                           tuple(sorted(partners[name.lower()])), name.lower() in LORDS,
                           recruitment_requirement=requirement)
                 for name, _, _, first, requirement in UNITS)


DEFAULT_ARMIES = {name.lower(): army for name, army, _, _, _ in UNITS}
FE15 = Game("fe15", "Fire Emblem Echoes: Shadows of Valentia", CAMPAIGNS, build_characters(),
            chapters(DEFAULT_ARMIES, set(UNIT_IDS)), SUPPORTS, route_restrictions=RESTRICTIONS,
            support_campaigns=CAMPAIGNS, postlude_campaign="act6", classes=CLASSES, class_profiles=CLASS_PROFILES)
