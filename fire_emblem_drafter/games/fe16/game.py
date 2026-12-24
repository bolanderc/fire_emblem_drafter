from types import SimpleNamespace

from ...models import Chapter, Character, Game, RouteChoice, RouteRestriction
from .classes import CLASSES, CLASS_PROFILES
from .data import (ACADEMY_MAPS, AM, CAMPAIGNS, CF, CINDERED, CINDERED_MAPS, HOUSE_LEADERS, PARALOGUES,
                   REQUIRED_LORDS, SS, STORY_CAMPAIGNS, UNIT_IDS, WAR_MAPS)
from .recruitment import available, enabled_recruits
from .supports import catalog_supports


SUPPORTS = catalog_supports()
CATALOG_OPTIONS = SimpleNamespace(include_ashen_wolves=True, include_dlc_anna=True, cindered_shadows_cleared_chapters=7)
BLACK_EAGLES = RouteRestriction("black-eagles", "Black Eagles route", (CF, SS), (
    RouteChoice(CF, "Crimson Flower", "Reach Edelgard C+ by Chapter 11, attend the coronation, and protect Edelgard", ("flayn", "seteth", "catherine", "cyril", "hilda")),
    RouteChoice(SS, "Silver Snow", "Side with the Church after the Chapter 11 battle", ("edelgard", "hubert", "jeritza")),
))


def chapter_id(campaign, number):
    return f"{campaign}:{number}"


def story_chapters(campaign, recruits):
    maps = tuple(enumerate(CINDERED_MAPS, 1)) if campaign == CINDERED else tuple(enumerate(ACADEMY_MAPS)) + tuple(enumerate(WAR_MAPS[campaign], 13))
    chapters = []
    for number, title in maps:
        present = tuple(unit for unit, data in recruits.items() if available(unit, data, campaign, number))
        guests = ()
        if number == 0:
            guests = tuple(unit for unit in ("edelgard", "dimitri", "claude") if unit not in present)
        elif campaign == AM and number == 19:
            guests = ("claude",)
        elif campaign in (SS, "verdant-wind") and number == (19 if campaign == SS else 20):
            guests = ("dedue",)
        chapters.append(Chapter(chapter_id(campaign, number), str(number), title, campaign,
                                available_character_ids=present, free_guest_character_ids=guests))
    return tuple(chapters)


def paralogue_chapter(campaign, slug, title, earliest, latest, recruits):
    usable = tuple(unit for unit, data in recruits.items() if any(available(unit, data, campaign, n)
                   for n in range(earliest, latest + 1)))
    return Chapter(f"{campaign}:paralogue:{slug}", f"{earliest}-{latest}", title, campaign,
                   optional=True, available_character_ids=usable)


def build_game():
    partners = {unit: set() for unit in UNIT_IDS}
    for support in SUPPORTS:
        a, b = support.character_ids
        partners[a].add(b)
        partners[b].add(a)
    recruitment_ids = {unit: [] for unit in UNIT_IDS}
    chapters = []
    for campaign in CAMPAIGNS:
        recruits = enabled_recruits(campaign, "male", CATALOG_OPTIONS, UNIT_IDS)
        for unit, data in recruits.items():
            recruitment_ids[unit].append(chapter_id(campaign, data.earliest_chapter))
        chapters.extend(story_chapters(campaign, recruits))
        existing = set()
        for slug, name, routes, start, end, _, _, _ in PARALOGUES:
            if campaign in routes and slug not in existing:
                existing.add(slug)
                chapters.append(paralogue_chapter(campaign, slug, name, start, end, recruits))
    lords = {unit for units in REQUIRED_LORDS.values() for unit in units}
    characters = tuple(Character(unit, unit.title(), "", tuple(recruitment_ids[unit]), tuple(sorted(partners[unit])), unit in lords)
                       for unit in UNIT_IDS)
    return Game("fe16", "Fire Emblem: Three Houses", CAMPAIGNS, characters, tuple(chapters), SUPPORTS,
                route_restrictions=(BLACK_EAGLES,), support_campaigns=CAMPAIGNS, classes=CLASSES, class_profiles=CLASS_PROFILES)


FE16 = build_game()
