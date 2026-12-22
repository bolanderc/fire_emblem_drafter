"""Awakening's native recruitment roster and world-map prerequisites."""

from ...models import Chapter, Character


# ID, display name, gender, canon class, recruitment map, reclass set.
ROSTER = (
    ("robin", "Robin", "variable", "tactician", "premonition", ("tactician",)),
    ("chrom", "Chrom", "male", "lord", "premonition", ("lord", "cavalier", "archer")),
    ("lissa", "Lissa", "female", "cleric", "p", ("cleric", "pegasus-knight", "troubadour")),
    ("frederick", "Frederick", "male", "great-knight", "p", ("cavalier", "knight", "wyvern-rider")),
    ("sully", "Sully", "female", "cavalier", "1", ("cavalier", "myrmidon", "wyvern-rider")),
    ("virion", "Virion", "male", "archer", "1", ("archer", "wyvern-rider", "mage")),
    ("stahl", "Stahl", "male", "cavalier", "2", ("cavalier", "archer", "myrmidon")),
    ("vaike", "Vaike", "male", "fighter", "2", ("fighter", "thief", "barbarian")),
    ("miriel", "Miriel", "female", "mage", "2", ("mage", "troubadour", "dark-mage")),
    ("sumia", "Sumia", "female", "pegasus-knight", "3", ("pegasus-knight", "knight", "cleric")),
    ("kellam", "Kellam", "male", "knight", "3", ("knight", "thief", "priest")),
    ("donnel", "Donnel", "male", "villager", "p1", ("villager", "fighter", "mercenary")),
    ("lonqu", "Lon'qu", "male", "myrmidon", "4", ("myrmidon", "thief", "wyvern-rider")),
    ("ricken", "Ricken", "male", "mage", "5", ("mage", "cavalier", "archer")),
    ("maribelle", "Maribelle", "female", "troubadour", "5", ("troubadour", "pegasus-knight", "mage")),
    ("panne", "Panne", "female", "taguel", "6", ("taguel", "thief", "wyvern-rider")),
    ("gaius", "Gaius", "male", "thief", "6", ("thief", "fighter", "myrmidon")),
    ("cordelia", "Cordelia", "female", "pegasus-knight", "7", ("pegasus-knight", "mercenary", "dark-mage")),
    ("gregor", "Gregor", "male", "mercenary", "8", ("mercenary", "barbarian", "myrmidon")),
    ("nowi", "Nowi", "female", "manakete", "8", ("manakete", "mage", "wyvern-rider")),
    ("libra", "Libra", "male", "war-monk", "9", ("priest", "mage", "dark-mage")),
    ("tharja", "Tharja", "female", "dark-mage", "9", ("dark-mage", "knight", "archer")),
    ("anna", "Anna", "female", "trickster", "p4", ("thief", "archer", "mage")),
    ("olivia", "Olivia", "female", "dancer", "11", ("dancer", "myrmidon", "pegasus-knight")),
    ("cherche", "Cherche", "female", "wyvern-rider", "12", ("wyvern-rider", "troubadour", "cleric")),
    ("henry", "Henry", "male", "dark-mage", "13", ("dark-mage", "barbarian", "thief")),
    ("lucina", "Lucina", "female", "lord", "13", ("lord", "cavalier", "archer")),
    ("sayri", "Say'ri", "female", "swordmaster", "15", ("myrmidon", "pegasus-knight", "wyvern-rider")),
    ("tiki", "Tiki", "female", "manakete", "p17", ("manakete", "wyvern-rider", "mage")),
    ("basilio", "Basilio", "male", "warrior", "23", ("fighter", "barbarian", "knight")),
    ("flavia", "Flavia", "female", "hero", "23", ("mercenary", "thief", "knight")),
    ("owain", "Owain", "male", "myrmidon", "p5", ("myrmidon", "priest", "barbarian")),
    ("inigo", "Inigo", "male", "mercenary", "p6", ("mercenary", "myrmidon", "barbarian")),
    ("brady", "Brady", "male", "priest", "p7", ("priest", "cavalier", "mage")),
    ("kjelle", "Kjelle", "female", "knight", "p8", ("knight", "myrmidon", "cavalier", "wyvern-rider")),
    ("cynthia", "Cynthia", "female", "pegasus-knight", "p9", ("pegasus-knight", "knight", "cleric")),
    ("severa", "Severa", "female", "mercenary", "p10", ("mercenary", "pegasus-knight", "dark-mage")),
    ("gerome", "Gerome", "male", "wyvern-rider", "p11", ("wyvern-rider", "fighter", "priest")),
    ("morgan", "Morgan", "variable", "tactician", "p12", ("tactician",)),
    ("yarne", "Yarne", "male", "taguel", "p13", ("taguel", "thief", "barbarian")),
    ("laurent", "Laurent", "male", "mage", "p14", ("mage", "barbarian", "dark-mage")),
    ("noire", "Noire", "female", "archer", "p15", ("archer", "knight", "dark-mage")),
    ("nah", "Nah", "female", "manakete", "p16", ("manakete", "wyvern-rider", "mage")),
    ("gangrel", "Gangrel", "male", "trickster", "p18", ("thief", "barbarian", "dark-mage")),
    ("walhart", "Walhart", "male", "conqueror", "p19", ("conqueror", "knight", "wyvern-rider")),
    ("emmeryn", "Emmeryn", "female", "sage", "p20", ("cleric", "pegasus-knight", "troubadour")),
    ("yenfay", "Yen'fay", "male", "swordmaster", "p21", ("myrmidon", "wyvern-rider", "archer")),
    ("aversa", "Aversa", "female", "dark-flier", "p22", ("pegasus-knight", "wyvern-rider", "dark-mage")),
    ("priam", "Priam", "male", "hero", "p23", ("mercenary", "myrmidon", "fighter")),
)
BY_ID = {row[0]: row for row in ROSTER}
FIXED_PARENT = dict(zip(
    ("lucina", "owain", "inigo", "brady", "kjelle", "cynthia", "severa", "gerome",
     "morgan", "yarne", "laurent", "noire", "nah"),
    ("chrom", "lissa", "olivia", "maribelle", "sully", "sumia", "cordelia", "cherche",
     "robin", "panne", "miriel", "tharja", "nowi"),
))
CHILDREN = frozenset(FIXED_PARENT)
OPTIONAL_CHILDREN = CHILDREN - {"lucina"}
SPOTPASS = frozenset(row[0] for row in ROSTER if row[4] in {f"p{i}" for i in range(18, 24)})
LORDS = frozenset(("chrom", "robin"))
MAIDEN = "village-maiden"
AFTER_MAP = frozenset(("lonqu", "lucina", "tiki", "walhart", "emmeryn", "aversa", "priam"))

STORY_NAMES = ("Invisible Ties", "The Verge of History", "Unwelcome Change", "Shepherds", "Warrior Realm",
               "Two Falchions", "The Exalt and the King", "Foreseer", "Incursion", "The Grimleal", "Emmeryn",
               "Renewal", "Mad King Gangrel", "The Seacomers", "Of Sacred Blood", "Flames on the Blue",
               "Smoldering Resistance", "Naga's Voice", "Inexorable Death", "Sibling Blades", "The Conqueror",
               "The Sword or the Knee", "Five Gemstones", "An Ill Presage", "Invisible Ties", "Awakening",
               "To Slay a God", "Grima")
STORY_MAPS = ("premonition", "p", *(str(i) for i in range(1, 26)), "endgame")
PARALOGUE_NAMES = ("Sickle to Sword", "The Secret Seller", "A Strangled Peace", "Anna the Merchant",
                   "Scion of Legend", "A Man for Flowers", "Noble Lineage", "A Duel Disgraced", "Wings of Justice",
                   "Ambivalence", "Twin Wyverns", "Disowned by Time", "Rival Bands", "Shadow in the Sands",
                   "A Shot from the Dark", "Daughter to Dragons", "The Threat of Silence", "The Dead King's Lament",
                   "Irreconcilable Paths", "A Hard Miracle", "Ghost of a Blade", "The Wellspring of Truth", "The Radiant Hero")
PARALOGUES = tuple(f"p{i}" for i in range(1, 24))
DLC_MAPS = ("lost-bloodlines-2", "smash-brethren-2")
DLC_CLASS_MAP = {"dread-fighter": DLC_MAPS[0], "bride": DLC_MAPS[1]}
MAP_RECRUITS = {number: tuple(row[0] for row in ROSTER if row[4] == number)
                for number in (*STORY_MAPS, *PARALOGUES)}
REQUIREMENTS = {
    "kellam": "Chrom talks to Kellam", "donnel": "Donnel gains a level and survives Paralogue 1",
    "gaius": "Chrom talks to Gaius", "libra": "Chrom talks to Libra", "tharja": "Chrom talks to Tharja",
    "anna": "Chrom talks to Anna", "sayri": "Chrom talks to Say'ri", "tiki": "Protect Tiki in Paralogue 17",
    "gangrel": "Chrom talks to Gangrel three times", "walhart": "Chrom fights Walhart",
    "emmeryn": "Emmeryn survives", "yenfay": "Say'ri talks to Yen'fay", "aversa": "The allied Aversa survives",
    "severa": "Severa reaches Holland", "laurent": "Chrom or Miriel visits the southwestern village",
    "noire": "Noire joins from turn 2",
}

# The chapter number is the last main chapter completed before these maps
# appear. World map access to some child paralogues has extra conditions.
PARALOGUE_UNLOCK = dict(zip(PARALOGUES, (3, 5, 7, 9, *(13 for _ in range(12)), 18, *(25 for _ in range(6)))))
MAP_ACCESS = {
    "p5": (("15",), ("p9", "p10")), "p6": (("15",), ("p12",)),
    "p7": (("16",), ("p6",), ("p12",)), "p9": (("p17",), ("p5",), ("p10",)),
    "p11": (("17",), ("p5",)),
}


def gender_of(unit, avatar_gender):
    if unit == "robin":
        return avatar_gender
    if unit == "morgan":
        return "female" if avatar_gender == "male" else "male"
    if unit == MAIDEN:
        return "female"
    return BY_ID[unit][2]


def build_characters(supports):
    partners = {unit: set() for unit in BY_ID}
    for support in supports:
        first, second = support.character_ids
        partners[first].add(second)
        partners[second].add(first)
    return tuple(Character(unit, name, "", (f"story:{number}",), tuple(sorted(partners[unit])),
                           is_lord=unit in LORDS, recruitment_requirement=REQUIREMENTS.get(
                               unit, f"Chrom or {BY_ID[FIXED_PARENT[unit]][1]} recruits {name}"
                               if unit in OPTIONAL_CHILDREN else ""))
                 for unit, name, _, _, number, _ in ROSTER)


def _potential_availability(number):
    if number == "premonition":
        return ("robin", "chrom")
    # Optional maps can be deferred until late in the story. The draft's
    # realized coverage is calculated with actual family and map access.
    if number not in STORY_MAPS:
        return tuple(unit for unit, _, _, _, join, _ in ROSTER if join != number or unit not in AFTER_MAP)
    stage = int(number) if number.isdigit() else 26 if number == "endgame" else 0
    available = []
    for unit, _, _, _, join, _ in ROSTER:
        if join.isdigit():
            first = int(join) + int(unit in AFTER_MAP)
        elif join in PARALOGUE_UNLOCK:
            first = PARALOGUE_UNLOCK[join] + 1
        else:
            first = 0
        if first <= stage:
            available.append(unit)
    return tuple(available)


def _chapter_requirement(number):
    recruits = MAP_RECRUITS.get(number, ())
    if number in PARALOGUES[4:16]:
        child = recruits[0]
        parent = BY_ID[FIXED_PARENT[child]][1]
        return f"After Chapter 13, {parent} is married and the world-map path is open"
    if number in PARALOGUES[17:]:
        return "Requires activated SpotPass data and completion of Chapter 25"
    if number in DLC_MAPS:
        return "Clear the DLC episode after Chapter 4 for the class-change item"
    if number in PARALOGUE_UNLOCK:
        return f"Complete Chapter {PARALOGUE_UNLOCK[number]}"
    return ""


CHAPTERS = tuple(Chapter(f"story:{number}", number, name, "story", optional=number not in STORY_MAPS,
                         requirement=_chapter_requirement(number), available_character_ids=_potential_availability(number))
                 for number, name in zip((*STORY_MAPS, *PARALOGUES, *DLC_MAPS),
                                         (*STORY_NAMES, *PARALOGUE_NAMES, "Lost Bloodlines 2", "Smash Brethren 2")))
