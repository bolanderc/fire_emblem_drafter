"""Recruitment windows and optional chapter reachability."""

from ...models import Chapter
from .data import AFTER_MAP, CAMPAIGNS, CHAPTER_NAMES, CHILD_MAP, CHILDREN, NAMES, RECRUITMENT, TEMPORARY


DLC_MAPS = {
    "dlc-anna": "Anna on the Run",
    "dlc-before-awakening": "Before Awakening",
    "dlc-royal-royale": "Royal Royale",
    "dlc-vanguard": "Vanguard Dawn",
    "dlc-grandmaster": "Hidden Truths 1",
    "dlc-ballistician": "Ballistician Blitz",
    "dlc-witch": "Witch's Trial",
}
DLC_CLASS_MAP = {
    "lodestar": "dlc-before-awakening", "great-lord": "dlc-before-awakening",
    "dread-fighter": "dlc-royal-royale", "dark-falcon": "dlc-royal-royale",
    "vanguard": "dlc-vanguard", "grandmaster": "dlc-grandmaster",
    "ballistician": "dlc-ballistician", "witch": "dlc-witch",
}
FIXED_DLC_ARMIES = frozenset(("dlc-royal-royale", "dlc-grandmaster"))
CASTLE_RECRUITS = {
    "izana": "Upgrade the Hot Spring to level 3 and complete another battle",
    "fuga": "Upgrade the Hot Spring to level 3 and complete another battle",
    "flora": "Upgrade a Launcher, Ballista or Fire Orb to level 3 and complete another battle",
    "yukimura": "Upgrade a puppet to level 3 and complete another battle",
}


def chapter_id(campaign, number):
    return f"{campaign}:{number}"


def first_story_map(campaign, unit, gender):
    number = RECRUITMENT[campaign][unit]
    if unit in ("felicia", "jakob"):
        return 6 if (unit == "felicia") == (gender == "male") else 16
    if number == "dlc-anna":
        return 7
    if number.endswith("x"):
        return 8
    return int(number.rstrip("~")) + (unit in AFTER_MAP[campaign])


def story_availability(campaign, gender, available, keep_kaze=True):
    maps = {}
    for index in range(29):
        number = str(index) if index < 28 else "endgame"
        units = {unit for unit in available - CHILDREN - {"mozu", "anna"}
                 if unit in RECRUITMENT[campaign] and first_story_map(campaign, unit, gender) <= index}
        for unit, window in TEMPORARY[campaign].items():
            if unit not in available:
                continue
            if unit in ("felicia", "jakob") and (unit == "felicia") != (gender == "male"):
                continue
            bounds = tuple(int(value) for value in window.split("-"))
            if bounds[0] <= index <= bounds[-1]:
                units.add(unit)
        if campaign == "birthright" and not keep_kaze and index >= 16:
            units.discard("kaze")
        if campaign == "conquest" and index == 15:
            units &= {"corrin", "azura", "gunter"}
        if campaign == "revelation":
            if index >= 18:
                units.discard("scarlet")
            if index >= 26:
                units.discard("gunter")
        maps[number] = units
    return maps


def available_maps(campaign, gender, available, solution, dlc_maps, keep_kaze=True):
    """Schedule optional maps when their prerequisites can be met."""
    reports = story_availability(campaign, gender, available, keep_kaze)
    optional_recruited = set()
    pending = {child for child in CHILDREN & available if solution.parents(child, gender)}
    if "mozu" in available:
        pending.add("mozu")
    for index in range(29):
        number = str(index) if index < 28 else "endgame"
        current = reports[number]
        if not (campaign == "conquest" and index == 15):
            current.update(optional_recruited)
        # Optional maps are played from the world map between story chapters.
        # Revelation 16–17 and chapter 27/endgame have no intervening break.
        if index >= 27 or campaign == "revelation" and index == 16:
            continue
        hub = {unit for unit in available - CHILDREN - {"mozu", "anna"}
               if first_story_map(campaign, unit, gender) <= index
               or (unit in AFTER_MAP[campaign] and first_story_map(campaign, unit, gender) == index + 1)}
        if index == 15:
            hub.update(available & {"felicia", "jakob"})
        if campaign == "birthright" and not keep_kaze and index >= 15:
            hub.discard("kaze")
        if campaign == "revelation":
            if index >= 18:
                hub.discard("scarlet")
            if index >= 25:
                hub.discard("gunter")
        if index == 6:
            for dlc in sorted(dlc_maps - FIXED_DLC_ARMIES):
                recruits = {"anna"} if dlc == "dlc-anna" else set()
                reports[dlc] = hub | recruits
                optional_recruited.update(recruits)
        if index >= 7:
            while True:
                ready = []
                for child in sorted(pending):
                    parents = set(solution.parents(child, gender)) if child != "mozu" else set()
                    if campaign == "birthright" and child == "midori" and index < 15:
                        continue
                    if parents <= hub | optional_recruited:
                        ready.append(child)
                if not ready:
                    break
                for child in ready:
                    number = RECRUITMENT[campaign][child]
                    reports[number] = hub | optional_recruited
                    if child not in AFTER_MAP[campaign]:
                        reports[number] = reports[number] | {child}
                    optional_recruited.add(child)
                    pending.remove(child)
        if index in (8, 17, 26):
            reports[f"invasion-{(index - 8) // 9 + 1}"] = hub | optional_recruited
    return reports


def guests(campaign, number):
    """Temporary-only units outside the permanent pool."""
    if campaign == "birthright" and number in ("2", "3"):
        return ("gunter",)
    if campaign == "conquest" and number in ("4", "5"):
        return ("rinkah", "sakura") if number == "5" else ("rinkah",)
    return ()


def catalog_chapters():
    chapters = []
    for campaign in CAMPAIGNS:
        available = set(RECRUITMENT[campaign])
        male = story_availability(campaign, "male", available)
        female = story_availability(campaign, "female", available)
        for number, name in CHAPTER_NAMES[campaign]:
            if number.endswith("x") and number not in RECRUITMENT[campaign].values():
                continue
            units = male.get(number, set()) | female.get(number, set())
            chapters.append(Chapter(chapter_id(campaign, number), number, name, campaign,
                                    optional=number.endswith("x"), available_character_ids=tuple(sorted(units)),
                                    free_guest_character_ids=guests(campaign, number)))
        for number, name in DLC_MAPS.items():
            chapters.append(Chapter(chapter_id(campaign, number), number, name, campaign, optional=True))
        for invasion in range(1, 4):
            number = f"invasion-{invasion}"
            chapters.append(Chapter(chapter_id(campaign, number), number, f"Castle Invasion {invasion}",
                                    campaign, optional=True))
    return tuple(chapters)


CHAPTERS = catalog_chapters()
