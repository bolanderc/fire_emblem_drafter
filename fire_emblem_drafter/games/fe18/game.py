"""Recruitment records and game catalog."""

from collections import defaultdict
from dataclasses import dataclass
from ...models import Character, Chapter, Game, UnitClass, CharacterClassProfile
from .data import CHARACTERS, CLASSES, MAPS, RECRUITMENT_DATA, QUESTS
from .supports import catalog_supports
from .calendar import DEADLINES, start_date

ROUTES = ("cai", "dietrich", "theodora", "leda")
SALVATION = "salvation"
LORDS = set(ROUTES) | {"eshmel"}
CLASSES_BY_ID = {row[0]: row for row in CLASSES}
SOURCES = {
    "dates": ("Western desert oasis markets", "Cai: Huge, Hairy Beasts (2 Dates), then cultivate"),
    "giants-meat": ("Sand-Shadow Fort: fixed giant, one per chapter", "Alecto: trade 10 Torment Grass per portion"),
    "glirmosa": ("Western Pasithea region", "Zephyr Hills near Dagsion; cultivate with Cai"),
    "sandworm-meat": ("Western desert sandworms", "Heretics' Cave", "Gila Village near Amru"),
    "kothar-gar": ("Kothar Lake", "Fishing outside Dagsion"),
    "paradise-fish": ("Lake Brontes near Megaira",),
    "bronze-axe": ("Dagsion Armory", "Megaira market", "Bakul exchange"),
    "iron-axe": ("Dagsion Armory", "Megaira market", "Bakul exchange"),
    "iron-bow": ("Dagsion Armory", "Other town armories and exchanges"),
    "iron-sword": ("Dagsion Armory", "Regia, Callianeira Port, Alecto, Grand Aragon, Breston"),
    "iron-spear": ("Dagsion Armory", "Megaira market", "Ginji exchange"),
    "pure-water": ("Dagsion item shop, 500G each", "Osiris item shop"),
    "violet-brooch": ("Axion Gorge bandit leader during My Late Sister's Accessory",),
    "rare-ginji": ("Mount Aegina after accepting Peter's Request",),
    "mothers-gift": ("Corroios Fort Ruins after accepting Ultand's Request",),
    "monument-verse": ("Cai: Secret Altar", "Dietrich/Theodora: Atla Peak"),
    "hingosh": ("Baina Oasis market, 1500G",),
    "blue-ginji": ("World-map gathering and material crates; restore Aurora's main temple",),
    "jyoppa": ("World-map gathering and material crates; restore Jurah's main temple",),
    "almamet": ("World-map gathering and material crates; restore Smyrnos's main temple",),
    "lazanibata": ("World-map gathering and material crates; restore Mars's main temple",),
    "lightstar": ("World-map gathering and material crates; restore Credna's main temple",),
    "dakka-monja": ("Vegetable Crate or Luxury Veg. Crate; restore Kalla's main temple",),
    "dagdan-aegis": ("Dagsion, during Jurah's Request",),
    "golden-helm": ("Nemea Cavern, during Mars's Request",),
    "desert-sunstone": ("Dragonbone Tangle, during Credna's Request",),
    "sandalwood": ("Brigadier Pass, during Kalla's Request",),
    "building-materials": ("Ribeira, Kassite and restored town markets",),
    "hakuren": ("World-map gathering and restored town markets",),
    "angelica": ("Starbirth Garden, Isle of Balor, Pale Raven's Perch; Messalina Orchards market, 1500G",),
    "magic-echo-shard": ("Combat art upgrade materials; acquire through exploration and rewards",),
}
QUEST_ITEMS = {"q-067": ("rare-ginji", 1), "q-068": ("mothers-gift", 1), "q-070": ("monument-verse", 1),
               "q-047": ("violet-brooch", 1), "q-043": ("hingosh", 1)}
LATER = {
    "talimun": ("para-talimun", 2), "anatolia": ("para-anatolia", 2), "bertrand": ("para-bertrand", 2),
    "orchel": ("para-orchel", 2), "centurio": ("q-079", 2), "aswan": ("", 5),
    "tahonia": ("", 5), "klapka": ("", 5), "anna": ("para-anna", 2),
}


@dataclass(frozen=True)
class Recruit:
    unit: str
    method: str
    contact: int
    month: int
    earliest: int
    date: str
    renown: int
    support: int
    gold: int
    items: tuple
    quests: tuple
    choices: tuple
    requirement: str = ""
    source_campaigns: tuple = ()
    source_classes: tuple = ()


def route_recruits(route):
    result = {row[1]: Recruit(*row[1:]) for row in RECRUITMENT_DATA if row[0] == route}
    # These recruits become permanent only on Dietrich's or Leda's War Arc.
    if route in ("dietrich", "leda"):
        result["creek"] = Recruit("creek", "optional", 9, 0, 15, "", 0, 0, 0, (), ("q-047",), (),
                                   "Complete My Late Sister's Accessory; defeat Creek in War Chapter 2.")
        result["nathan"] = Recruit("nathan", "optional", 9, 0, 16, "", 0, 0, 0, (), ("q-047",), (),
                                    "Recruit Creek and have him defeat Nathan in War Chapter 3.")
    return result


def salvation_recruits(records, routes, quest_ids, assume_all, item_purchase_discount=0, anna_shop_cleared=False):
    result = {}
    for unit in ("eshmel", "hong-hua", "troy"):
        result[unit] = Recruit(unit, "lord" if unit == "eshmel" else "auto", 1, 0, 1, "", 0, 0, 0, (), (), ())
    for route in routes:
        result[route] = Recruit(route, "lord", 1, 0, 1, "", 0, 0, 0, (), (), (),
                                "Complete the Flame Lord's Parts I and II.", (route,))
    for unit, versions in records.items():
        if unit in result:
            continue
        result[unit] = Recruit(unit, "optional", 2, 0, 2, "", 0, 0, 0, (), (), (),
                               "Re-recruit in Dagsion from an earlier War Arc record.",
                               tuple(sorted(versions)), tuple(versions[r] for r in sorted(versions)))
    for unit, (quest, first) in LATER.items():
        if unit in ("talimun", "anatolia", "bertrand", "orchel", "anna") and not (assume_all or quest in quest_ids):
            continue
        if unit in ("aswan", "tahonia") and not set(routes) & {"cai", "leda"}:
            continue
        if unit == "klapka" and "theodora" not in routes:
            continue
        if unit == "centurio" and "cai" not in routes and not assume_all:
            continue
        local_quest = (quest,) if quest == "q-079" else ()
        requirement = {
            "talimun": "Complete Secret of the Vanished Carriage in Part I.",
            "anatolia": "Complete Queen of the Erased in Part I.",
            "bertrand": "Complete Friendly Match with Brigid's King in Part I.",
            "orchel": "Complete Orchel's Regret in Part I.",
            "centurio": "Complete Rescue Centurio at Elissa Pass and report in Dagsion.",
            "aswan": "Keep Aswan and Tahonia alive in Cai's or Leda's War Chapter 3; defeat Hanno.",
            "tahonia": "Keep Aswan and Tahonia alive in Cai's or Leda's War Chapter 3; defeat Hanno.",
            "klapka": "Complete Theodora's War Arc; keep Klapka alive during the battle with Mahadu.",
            "anna": "Complete Golden Secret, clear its route, and buy out Anna's shop in Part III.",
        }[unit]
        gold = (120000 * (100 - item_purchase_discount) // 100
                if unit == "anna" and not anna_shop_cleared else 0)
        result[unit] = Recruit(unit, "optional", first, 0, first, "", 0, 0, gold, (), local_quest, (), requirement)
    return result


def chapter_id(route, n):
    if route == SALVATION:
        return f"{route}:section:{n}"
    return f"{route}:part1:{n}" if n <= 12 else f"{route}:part2:{n-12}"


def quest_id(route, quest):
    return f"{route}:quest:{quest}"


def story_chapters(route, recruits, planned):
    titles = MAPS[route] + (() if route == SALVATION else MAPS["war"])
    chapters = []
    for n, name in enumerate(titles, 1):
        available = tuple(sorted(unit for unit, row in recruits.items() if planned.get(unit, row.earliest) <= n))
        cid = chapter_id(route, n)
        chapters.append(Chapter(cid, str(n), name, route, available_character_ids=tuple(u for u in available if not (route == SALVATION and n == 5 and u == "klapka"))))
        if route == SALVATION:
            additional = {4: ("Baozi — Daimos Plateau",), 5: ("Mahadu — Kurdelinde Ruins", "Cohen and Maria — Hecatoncheir Fortress"),
                          6: ("Balor — Temple of Balor", "Underworld Pillar")}.get(n, ())
            for index, title in enumerate(additional, 2):
                chapters.append(Chapter(f"{cid}:battle:{index}", str(n), title, route, available_character_ids=tuple(u for u in available if not (n == 5 and index == 2 and u == "klapka"))))
    return tuple(chapters)


def quest_chapter(route, quest, chapter, recruits, planned):
    name = QUESTS[quest][0] if quest in QUESTS else quest
    return Chapter(quest_id(route, quest), str(chapter), name, route, optional=True,
                   available_character_ids=tuple(sorted(unit for unit in recruits
                       if planned.get(unit, recruits[unit].earliest) < chapter
                       or (planned.get(unit, recruits[unit].earliest) == chapter and quest not in recruits[unit].quests))))


def build_game():
    supports = catalog_supports()
    partners = defaultdict(set)
    for pair in supports:
        a, b = pair.character_ids
        partners[a].add(b)
        partners[b].add(a)
    chapters, joins = [], defaultdict(list)
    all_records = defaultdict(dict)
    for route in ROUTES:
        recruits = route_recruits(route)
        chapters.extend(story_chapters(route, recruits, {}))
        for unit, row in recruits.items():
            joins[unit].append(chapter_id(route, row.earliest))
            all_records[unit][route] = CHARACTERS[unit][2]
        chapters.extend(quest_chapter(route, q, data[2][route][0], recruits, {}) for q, data in QUESTS.items()
                        if route in data[2] and data[2][route][0] is not None and (data[7] or q.startswith("para-") or q == "q-047"))
    recruits = salvation_recruits(all_records, ROUTES, set(QUESTS), True)
    chapters.extend(story_chapters(SALVATION, recruits, {}))
    for unit, row in recruits.items():
        joins[unit].append(chapter_id(SALVATION, row.earliest))
    chapters.extend(quest_chapter(SALVATION, q, data[2][SALVATION][0], recruits, {}) for q, data in QUESTS.items()
                    if SALVATION in data[2] and data[2][SALVATION][0] is not None and data[7])
    chars = tuple(Character(unit, data[0], "", tuple(joins[unit]), tuple(sorted(partners[unit])), unit in LORDS)
                  for unit, data in CHARACTERS.items())
    classes = tuple(UnitClass(row[0], row[1], row[0], row[2]) for row in CLASSES)
    profiles = tuple(CharacterClassProfile(unit, data[2]) for unit, data in CHARACTERS.items())
    return Game("fe18", "Fire Emblem: Fortune's Weave", ROUTES + (SALVATION,), chars, tuple(chapters), supports,
                support_campaigns=ROUTES + (SALVATION,), classes=classes, class_profiles=profiles)


FE18 = build_game()
