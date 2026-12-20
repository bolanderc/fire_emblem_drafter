"""Roster and chapter availability for Radiant Dawn.

Playable availability uses the earliest recruitment opportunity. The final part's
flexible units are eligible for each army, subject to a single legal assignment.
"""

from ...models import Character, Chapter

COMMANDERS = frozenset(("micaiah", "ike", "elincia", "nephenee", "lucia", "geoffrey", "tibarn"))
PROTAGONISTS = frozenset(("micaiah", "ike"))
HERONS = frozenset(("rafiel", "leanne", "reyson"))
TOWER_MANDATORY = frozenset(("ike", "micaiah", "sothe", "sanaki", "ena", "kurthnaga"))
TOWER_LATE = frozenset(("nasir", "gareth", "lehran"))
NEW_GAME_PLUS = frozenset(("pelleas", "lehran"))

# Name, affinity, first playable map, availability before Part IV.
# Jill and Zihark's rows describe staying with Micaiah.
_ROSTER = (
    ("Micaiah", "dark", "1-p", "1-p 1-1 1-2 1-3 1-4 1-5 1-6-1 1-6-2 1-7 1-8 1-9 1-e 3-6 3-12 3-13"),
    ("Edward", "light", "1-p", "1-p 1-1 1-2 1-3 1-4 1-5 1-6-1 1-6-2 1-7 1-8 1-e 3-6 3-12 3-13"),
    ("Leonardo", "water", "1-p", "1-p 1-1 1-2 1-3 1-4 1-5 1-6-1 1-6-2 1-7 1-8 1-e 3-6 3-12 3-13"),
    ("Nolan", "earth", "1-1", "1-1 1-2 1-3 1-4 1-5 1-6-1 1-6-2 1-7 1-8 1-e 3-6 3-12 3-13"),
    ("Laura", "wind", "1-2", "1-2 1-3 1-4 1-5 1-6-1 1-6-2 1-7 1-8 1-e 3-6 3-12 3-13"),
    ("Sothe", "wind", "1-2", "1-2 1-3 1-4 1-5 1-6-1 1-6-2 1-7 1-8 1-e 3-6 3-12 3-13"),
    ("Ilyana", "light", "1-3", "1-3 1-4 1-5 1-6-1 1-6-2 1-7 1-8 1-e 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Aran", "thunder", "1-3", "1-3 1-4 1-5 1-6-1 1-6-2 1-7 1-8 1-e 3-6 3-12 3-13"),
    ("Meg", "heaven", "1-4", "1-4 1-5 1-6-1 1-6-2 1-7 1-8 1-e 3-6 3-12 3-13"),
    ("Volug", "earth", "1-5", "1-5 1-6-1 1-6-2 1-7 1-8 1-e 3-6 3-12 3-13"),
    ("Tauroneo", "thunder", "1-6-1", "1-6-1 1-6-2 3-12 3-13"),
    ("Jill", "thunder", "1-6-1", "1-6-1 1-6-2 1-7 1-e 3-6 3-12 3-13"),
    ("Zihark", "earth", "1-6-1", "1-6-1 1-6-2 1-7 1-8 1-e 3-6 3-12 3-13"),
    ("Fiona", "earth", "1-7", "1-7 1-e 3-6 3-12 3-13"),
    ("Tormod", "fire", "1-7", "1-7 1-8 1-e"),
    ("Muarim", "thunder", "1-7", "1-7 1-8 1-e"),
    ("Vika", "wind", "1-7", "1-7 1-8 1-e"),
    ("Rafiel", "heaven", "1-8", "1-8 1-e"),
    ("Nailah", "wind", "1-8", "1-8 1-e"),
    ("Black Knight", "dark", "1-9", "1-9 1-e 3-6"),
    ("Elincia", "heaven", "2-p", "2-p 2-e"),
    ("Marcia", "fire", "2-p", "2-p 2-3 2-e 3-9 3-11 3-e"),
    ("Nealuchi", "fire", "2-p", "2-p 2-2 2-e"),
    ("Leanne", "water", "2-p", "2-p 2-2 2-e 3-11"),
    ("Haar", "wind", "2-p", "2-p 2-e 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Brom", "water", "2-1", "2-1 2-2 2-e 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Nephenee", "wind", "2-1", "2-1 2-2 2-e 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Heather", "fire", "2-1", "2-1 2-2 2-e 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Lucia", "earth", "2-2", "2-2"),
    ("Lethe", "heaven", "2-2", "2-2 2-e 3-4 3-7 3-8 3-10 3-11 3-e"),
    ("Mordecai", "water", "2-2", "2-2 2-e 3-4 3-7 3-8 3-10 3-11 3-e"),
    ("Geoffrey", "fire", "2-3", "2-3 2-e 3-9"),
    ("Kieran", "wind", "2-3", "2-3 2-e 3-9 3-11 3-e"),
    ("Astrid", "wind", "2-3", "2-3 2-e 3-9 3-11 3-e"),
    ("Makalov", "thunder", "2-3", "2-3 2-e 3-9 3-11 3-e"),
    ("Danved", "fire", "2-3", "2-3 2-e 3-9 3-11 3-e"),
    ("Calill", "dark", "2-e", "2-e 3-9 3-11 3-e"),
    ("Ike", "earth", "3-p", "3-p 3-1 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Titania", "light", "3-p", "3-p 3-1 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Soren", "dark", "3-p", "3-p 3-1 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Mist", "water", "3-p", "3-p 3-1 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Rolf", "wind", "3-p", "3-p 3-1 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Boyd", "fire", "3-p", "3-p 3-1 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Oscar", "earth", "3-p", "3-p 3-1 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Shinon", "thunder", "3-p", "3-p 3-1 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Gatrie", "light", "3-p", "3-p 3-1 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Rhys", "fire", "3-p", "3-p 3-1 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Mia", "fire", "3-p", "3-p 3-1 3-2 3-3 3-4 3-5 3-7 3-8 3-10 3-11 3-e"),
    ("Ranulf", "wind", "3-4", "3-4 3-7 3-8 3-10 3-11 3-e"),
    ("Kyza", "light", "3-4", "3-4 3-7 3-8 3-10 3-11 3-e"),
    ("Lyre", "thunder", "3-4", "3-4 3-7 3-8 3-10 3-11 3-e"),
    ("Reyson", "fire", "3-5", "3-5 3-7 3-8 3-10 3-e"),
    ("Janaff", "thunder", "3-7", "3-7 3-8 3-10 3-11 3-e"),
    ("Ulki", "water", "3-7", "3-7 3-8 3-10 3-11 3-e"),
    ("Sigrun", "water", "3-11", "3-11 3-e"),
    ("Tanith", "earth", "3-11", "3-11 3-e"),
    ("Skrimir", "fire", "4-p", ""),
    ("Sanaki", "light", "4-p", ""),
    ("Naesala", "dark", "4-p", ""),
    ("Tibarn", "heaven", "4-2", ""),
    ("Pelleas", "water", "4-2", ""),
    ("Stefan", "heaven", "4-3", ""),
    ("Oliver", "fire", "4-4", ""),
    ("Bastian", "wind", "4-5", ""),
    ("Volke", "wind", "4-5", ""),
    ("Caineghis", "earth", "4-e-1", ""),
    ("Giffca", "dark", "4-e-1", ""),
    ("Kurthnaga", "water", "4-e-1", ""),
    ("Ena", "earth", "4-e-1", ""),
    ("Renning", "earth", "4-e-1", ""),
    ("Gareth", "thunder", "4-e-4", ""),
    ("Nasir", "light", "4-e-4", ""),
    ("Lehran", "light", "4-e-5", ""),
)

FLEXIBLE_UNITS = frozenset((
    "edward", "leonardo", "nolan", "laura", "ilyana", "aran",
    "meg", "volug", "jill", "zihark", "fiona", "marcia",
    "nealuchi", "haar", "brom", "nephenee", "heather", "lethe",
    "mordecai", "kieran", "astrid", "makalov", "danved", "calill",
    "rolf", "boyd", "oscar", "shinon", "gatrie", "rhys",
    "mia", "kyza", "lyre", "janaff", "ulki", "tanith",
))

# Each initial army has 20 places, including its fixed roster.
ARMIES = (
    ("silver", "4-p", "4-3", 15, frozenset(("micaiah", "sothe", "leanne", "skrimir", "sigrun")),
     frozenset(("sanaki", "naesala")), frozenset(("stefan",))),
    ("greil", "4-1", "4-4", 14, frozenset(("ike", "mist", "nailah", "rafiel", "titania", "soren")),
     frozenset(), frozenset(("tormod", "muarim", "vika", "oliver"))),
    ("hawk", "4-2", "4-5", 14, frozenset(("tibarn", "reyson", "ranulf", "elincia", "lucia", "tauroneo")),
     frozenset(("pelleas",)), frozenset(("geoffrey", "bastian", "volke"))),
)
# Tibarn is present for army allocation; his first playable map is 4-2.
TOWER_MAPS = tuple(f"4-e-{number}" for number in range(1, 6))
ARMY_MAPS = frozenset(chapter for _, first, second, *_ in ARMIES for chapter in (first, second))

_CHAPTER_NAMES = (
    ("1-p", "Under Gray Skies"),
    ("1-1", "Maiden of Miracles"),
    ("1-2", "The Dispossessed"),
    ("1-3", "A Faint Light"),
    ("1-4", "A Distant Voice"),
    ("1-5", "The Lost Heir"),
    ("1-6-1", "Raise the Standard"),
    ("1-6-2", "Raise the Standard"),
    ("1-7", "A Gathering Hope"),
    ("1-8", "Glory Unwanted"),
    ("1-9", "One Survives"),
    ("1-e", "Daein, Arise!"),
    ("2-p", "On Drifting Clouds"),
    ("2-1", "Winds of Rebellion"),
    ("2-2", "Tides of Intrigue"),
    ("2-3", "Geoffrey's Charge"),
    ("2-e", "Elincia's Gambit"),
    ("3-p", "The Great Advance"),
    ("3-1", "Laguz and Beorc"),
    ("3-2", "Stormclouds"),
    ("3-3", "River Crossing"),
    ("3-4", "The General's Hand"),
    ("3-5", "Retreat!"),
    ("3-6", "A Reason to Fight"),
    ("3-7", "Rivals Collide"),
    ("3-8", "Incandescent Glow"),
    ("3-9", "Marauders"),
    ("3-10", "The Heart of Crimea"),
    ("3-11", "Just Cause"),
    ("3-12", "The Price"),
    ("3-13", "Blood Contract"),
    ("3-e", "From Pain, Awakening"),
    ("4-p", "Chaos Named"),
    ("4-1", "Road to the Empire"),
    ("4-2", "Silent World"),
    ("4-3", "Distortions"),
    ("4-4", "Revelations"),
    ("4-5", "Unforgivable Sin"),
    ("4-e-1", "Rebirth (1)"),
    ("4-e-2", "Rebirth (2)"),
    ("4-e-3", "Rebirth (3)"),
    ("4-e-4", "Rebirth (4)"),
    ("4-e-5", "Rebirth (5)"),
)

_RECRUITMENT_REQUIREMENTS = {
    "pelleas": "Load Clear Data and spare Pelleas in Chapter 3-13",
    "lehran": "Load Clear Data, deploy the Black Knight in 1-E, have Ike fight him in 3-7 with both surviving, and view Ike's memory in 4-E-2",
    "nasir": "Survive Chapter 4-E-3",
    "gareth": "Survive Chapter 4-E-3",
}


def character_id(name):
    return name.lower().replace(" ", "-")


def build_characters():
    buddy_ids = tuple(character_id(name) for name, _, _, _ in _ROSTER
                      if name not in ("Black Knight", "Lehran"))
    return tuple(
        Character(
            character_id(name), name, affinity, (f"story:{first}",),
            tuple(partner for partner in buddy_ids if partner != character_id(name))
            if character_id(name) in buddy_ids else (),
            is_lord=character_id(name) in COMMANDERS,
            free=name == "Black Knight",
            recruitment_requirement=_RECRUITMENT_REQUIREMENTS.get(character_id(name), ""),
        )
        for name, affinity, first, _ in _ROSTER
    )


CHARACTERS = build_characters()

# Part III routes: switching in 3-7 or the finale changes only these maps.
DEFECTOR_MAPS = {
    "stay": frozenset(("3-6", "3-12", "3-13")),
    "early": frozenset(("3-6", "3-7", "3-8", "3-10", "3-11", "3-e")),
    "late": frozenset(("3-6", "3-12", "3-13", "3-e")),
}
DEFECTORS = ("jill", "zihark")


def _available(character_id_, map_id, early_maps):
    if character_id_ == "black-knight":
        return False
    if map_id in TOWER_MAPS:
        if character_id_ == "lehran":
            return map_id == "4-e-5"
        if character_id_ in TOWER_LATE:
            return map_id in ("4-e-4", "4-e-5")
        return True
    if map_id in ARMY_MAPS:
        for _, first, second, _, fixed, first_arrivals, later_arrivals in ARMIES:
            if map_id == first:
                return character_id_ in FLEXIBLE_UNITS | fixed | first_arrivals
            if map_id == second:
                return character_id_ in FLEXIBLE_UNITS | fixed | first_arrivals | later_arrivals
    if character_id_ in DEFECTORS and map_id.startswith("3-"):
        return any(map_id in maps for maps in DEFECTOR_MAPS.values())
    return map_id in early_maps.split()


CHAPTERS = tuple(
    Chapter(
        f"story:{map_id}", map_id, name, "story",
        available_character_ids=tuple(
            character_id(unit_name) for unit_name, _, _, early_maps in _ROSTER
            if _available(character_id(unit_name), map_id, early_maps)
        ),
        free_guest_character_ids=("black-knight",) if map_id in ("1-9", "1-e", "3-6") else (),
    )
    for map_id, name in _CHAPTER_NAMES
)
