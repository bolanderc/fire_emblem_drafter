"""Emblem inventory, scripted combat pairings and Arena availability."""

from dataclasses import replace
from ...drafting.result import EngageEmblem, EngageScriptedPairing
from .data import PARALOGUES, PROFICIENCIES


BASE_EMBLEMS = {
    "marth": ("Marth", ((4, 10), (23, 26)), ((5, 10), (23, 26))),
    "sigurd": ("Sigurd", ((4, 10), (18, 21), (23, 26)), ((5, 10), (18, 21), (23, 26))),
    "celica": ("Celica", ((5, 10), (21, 21), (23, 26)), ((5, 10), (21, 21), (23, 26))),
    "micaiah": ("Micaiah", ((7, 10), (20, 21), (23, 26)), ((7, 10), (20, 21), (23, 26))),
    "roy": ("Roy", ((9, 10), (20, 21), (23, 26)), ((9, 10), (20, 21), (23, 26))),
    "leif": ("Leif", ((9, 10), (18, 21), (23, 26)), ((9, 10), (18, 21), (23, 26))),
    "lucina": ("Lucina", ((12, 21), (23, 26)), ((12, 21), (23, 26))),
    "lyn": ("Lyn", ((12, 21), (23, 26)), ((12, 21), (23, 26))),
    "ike": ("Ike", ((14, 21), (23, 26)), ((14, 21), (23, 26))),
    "byleth": ("Byleth", ((15, 21), (23, 26)), ((15, 21), (23, 26))),
    "corrin": ("Corrin", ((16, 21), (23, 26)), ((16, 21), (23, 26))),
    "eirika": ("Eirika / Ephraim", ((17, 21), (23, 26)), ((17, 21), (23, 26))),
}
DLC_EMBLEMS = {
    "edelgard": ("Edelgard / Dimitri / Claude", ""),
    "tiki": ("Tiki", "the-ancestor"),
    "hector": ("Hector", "the-brash-general"),
    "veronica": ("Veronica", "the-lonely-heir"),
    "soren": ("Soren", "the-radiant-strategist"),
    "camilla": ("Camilla", "the-doting-sister"),
    "chrom": ("Chrom / Robin", "the-shepherd-exalt"),
}
DIVINE_PARALOGUES = tuple((slug, slug.replace("-", " ").title(), 7, emblem)
                          for emblem, (_, slug) in DLC_EMBLEMS.items() if slug)
BOND_MAPS = {emblem: slug for slug, _, _, emblem in PARALOGUES if emblem}
SCRIPTED_PAIRINGS = (
    EngageScriptedPairing(0, "marth", "alear", "Prologue tutorial"),
    EngageScriptedPairing(1, "marth", "alear", "Acquired during battle"),
    EngageScriptedPairing(2, "marth", "alear", "Tutorial loadout"),
    EngageScriptedPairing(3, "marth", "alear", "Tutorial loadout"),
    EngageScriptedPairing(4, "celica", "celine", "Joins equipped"),
    EngageScriptedPairing(6, "micaiah", "yunaka", "After recovering the ring from the thief"),
    EngageScriptedPairing(8, "roy", "diamant", "Joins equipped"),
    EngageScriptedPairing(11, "lucina", "alear", "When Ivy's group appears"),
    EngageScriptedPairing(11, "lyn", "ivy", "When Ivy's group appears"),
    EngageScriptedPairing(13, "ike", "timerra", "Joins equipped"),
    EngageScriptedPairing(15, "corrin", "seadall", "After Alear talks to Seadall"),
    EngageScriptedPairing(16, "eirika", "rosado", "Joins equipped"),
    EngageScriptedPairing(22, "marth", "alear", "Dark Emblem at the start"),
)


def emblem_catalog(include_dlc):
    rows = []
    for emblem, (name, windows, training) in BASE_EMBLEMS.items():
        rows.append(EngageEmblem(emblem, name, "", False, windows, (), training, PROFICIENCIES[emblem],
                                 bond_cap_paralogue_id="story:paralogue:" + BOND_MAPS[emblem]))
    if include_dlc:
        for emblem, (name, slug) in DLC_EMBLEMS.items():
            rows.append(EngageEmblem(emblem, name, "", True, ((7, 26),), (), ((7, 10), (12, 21), (23, 26)),
                                     PROFICIENCIES[emblem], "story:paralogue:" + slug if slug else ""))
    return tuple(rows)


def training_chapter(emblem, first_available):
    # Training is conducted at preparations, not during a joining battle.
    for start, end in emblem.training_windows:
        chapter = max(start, first_available)
        if chapter <= end:
            return chapter
    return None


def assign_emblems(catalog, owners, recruits, rng):
    if not owners:
        raise ValueError("Emblem randomization requires at least one drafted or free unit")
    from .game import preparation_chapter

    owners = sorted(owners)
    rng.shuffle(owners)
    rings = list(catalog)
    rng.shuffle(rings)
    result = []
    for index, emblem in enumerate(rings):
        unit = owners[index % len(owners)]
        chapters = tuple(n for start, end in emblem.availability_windows for n in range(start, end + 1)
                         if n >= preparation_chapter(recruits[unit])
                         and not any(s.chapter == n and s.character_id == unit and s.emblem_id != emblem.emblem_id
                                     for s in SCRIPTED_PAIRINGS))
        result.append(replace(emblem, character_id=unit, usable_story_chapters=chapters))
    return tuple(sorted(result, key=lambda item: item.emblem_id))
