"""Named recruits, route requirements and map order for Shadow Dragon."""

from ...models import Character, Chapter, CharacterClassProfile
from .supports import SUPPORT_ROWS

CAMPAIGNS = ("normal", "hard")
PROLOGUE_COMPANIONS = frozenset(("frey", "abel", "cain", "jagen", "gordin"))
NORMAL_ONLY = frozenset(("frey", "norne"))
GAIDEN_RECRUITS = {"6x": "athena", "12x": "horace", "17x": "etzel", "20x": "ymir", "24x": "nagi"}
SURVIVOR_GAIDENS = ("6x", "12x", "17x", "20x")
# For these units, recruitment occurs at a chapter's end; they can play from
# the following map, unlike units who join while the map is in progress.
AFTER_MAP = frozenset(("horace", "etzel", "ymir", "nagi"))

# Name, canon class, reclass set, first recruitment chapter in Normal.
# Early Hard recruits instead join in Chapter 1.
_ROSTER = (
    ("Marth", "lord", "", "p1"),
    ("Frey", "cavalier", "male-a", "p2"),
    ("Abel", "cavalier", "male-a", "p2"),
    ("Cain", "cavalier", "male-a", "p2"),
    ("Jagen", "paladin", "male-a", "p2"),
    ("Gordin", "archer", "male-a", "p4"),
    ("Draug", "knight", "male-b", "p4"),
    ("Norne", "archer", "female", "p4"),
    ("Caeda", "pegasus-knight", "female", "1"),
    ("Wrys", "curate", "male-a", "1"),
    ("Ogma", "mercenary", "male-b", "2"),
    ("Barst", "fighter", "male-b", "2"),
    ("Bord", "fighter", "male-b", "2"),
    ("Cord", "fighter", "male-b", "2"),
    ("Castor", "hunter", "male-b", "2"),
    ("Darros", "pirate", "male-b", "2"),
    ("Julian", "thief", "", "3"),
    ("Lena", "cleric", "female", "3"),
    ("Navarre", "myrmidon", "male-a", "3"),
    ("Merric", "mage", "male-a", "4"),
    ("Matthis", "cavalier", "male-a", "4"),
    ("Hardin", "cavalier", "male-a", "5"),
    ("Wolf", "horseman", "male-b", "5"),
    ("Sedgar", "horseman", "male-b", "5"),
    ("Roshea", "cavalier", "male-a", "5"),
    ("Vyland", "cavalier", "male-a", "5"),
    ("Wendell", "sage", "male-a", "5"),
    ("Rickard", "thief", "", "6"),
    ("Athena", "myrmidon", "female", "6x"),
    ("Bantu", "manakete", "", "7"),
    ("Caesar", "mercenary", "male-b", "8"),
    ("Radd", "myrmidon", "male-a", "8"),
    ("Roger", "knight", "male-b", "8"),
    ("Jeorge", "sniper", "male-a", "9"),
    ("Maria", "cleric", "female", "10"),
    ("Minerva", "dracoknight", "female", "10"),
    ("Linde", "mage", "female", "11"),
    ("Jake", "ballistician", "", "11"),
    ("Midia", "paladin", "female", "12"),
    ("Dolph", "knight", "male-b", "12"),
    ("Macellan", "knight", "male-b", "12"),
    ("Tomas", "archer", "male-a", "12"),
    ("Boah", "bishop", "male-a", "12"),
    ("Horace", "general", "male-b", "12x"),
    ("Beck", "ballistician", "", "13"),
    ("Astram", "hero", "male-b", "13"),
    ("Palla", "pegasus-knight", "female", "14"),
    ("Catria", "pegasus-knight", "female", "14"),
    ("Arran", "paladin", "male-a", "16"),
    ("Samson", "hero", "male-b", "16"),
    ("Xane", "freelancer", "", "16"),
    ("Etzel", "sorcerer", "male-b", "17x"),
    ("Est", "pegasus-knight", "female", "18"),
    ("Tiki", "manakete", "", "19"),
    ("Lorenz", "general", "male-b", "20"),
    ("Ymir", "warrior", "male-b", "20x"),
    ("Elice", "cleric", "female", "24"),
    ("Nagi", "manakete", "", "24x"),
    ("Gotoh", "sage", "male-a", "endgame"),
)

_CHAPTER_NAMES = (
    ("p1", "Prologue I"),
    ("p2", "Prologue II"),
    ("p3", "Prologue III"),
    ("p4", "Prologue IV"),
    ("1", "Marth Embarks"),
    ("2", "The Pirates of Galder"),
    ("3", "A Brush in the Teeth"),
    ("4", "Battle in the Lea"),
    ("5", "Champions of Aurelis"),
    ("6", "Fire Emblem"),
    ("6x", "In War's Grip"),
    ("7", "Lefcandith Gauntlet"),
    ("8", "Port Warren"),
    ("9", "The Pyrathi Dragon"),
    ("10", "Princess Minerva"),
    ("11", "Knorda Market"),
    ("12", "The Ageless Palace"),
    ("12x", "A Traitor's Worth"),
    ("13", "The Wooden Cavalry"),
    ("14", "Land of Sorrow"),
    ("15", "An Oasis of Magic"),
    ("16", "The Battle for Altea"),
    ("17", "Star and Savior"),
    ("17x", "Helena Castle"),
    ("18", "The Sable Order"),
    ("19", "Manakete Princess"),
    ("20", "Camus the Sable"),
    ("20x", "The Lair of Fire"),
    ("21", "Clash in Macedon"),
    ("22", "A Knight-Filled Sky"),
    ("23", "Dark Pontifex"),
    ("24", "The Dragonkin Realm"),
    ("24x", "The Alterspire"),
    ("endgame", "Chosen by Fate"),
)
CHAPTER_ORDER = {number: index for index, (number, _) in enumerate(_CHAPTER_NAMES)}

_REQUIREMENTS = {
    "frey": "Normal mode only",
    "norne": "Normal mode; finish the prologue with at most four survivors before Draug joins",
    "athena": "Enter 6x with at most 15 surviving units at the end of Chapter 6; visit her village",
    "horace": "Enter 12x with at most 15 surviving units at the end of Chapter 12; spare Horace",
    "etzel": "Enter 17x with at most 15 surviving units at the end of Chapter 17; spare Etzel",
    "ymir": "Enter 20x with at most 15 surviving units at the end of Chapter 20; speak to Ymir",
    "nagi": "Reach 24x without a living recruited Tiki or the Falchion in the party's possession",
    "gotoh": "Skip Chapter 24x",
    "arran": "Visit Arran's village in Chapter 16",
    "samson": "Visit Samson's village in Chapter 16",
    "minerva": "Recruit Maria first, then speak to Minerva with Marth",
    "tiki": "Recruit Tiki with Bantu",
    "astram": "Recruit Astram with Midia",
    "roger": "Recruit Roger with Caeda",
    "jake": "Visit Anna's village, then recruit Jake with Caeda",
}


def recruitment_number(character_id, normal_number, campaign):
    if campaign == "hard":
        if character_id in NORMAL_ONLY:
            return None
        if normal_number.startswith("p"):
            return "1"
    return normal_number


def _first_playable(character_id, number, campaign):
    if campaign == "normal" and character_id in ("cain", "jagen"):
        return "p3"
    if campaign == "normal" and character_id in ("draug", "norne"):
        return "1"
    if character_id in AFTER_MAP:
        return _CHAPTER_NAMES[CHAPTER_ORDER[number] + 1][0]
    return number


FIRST_PLAYABLE = {
    campaign: {
        name.lower(): _first_playable(name.lower(), number, campaign)
        for name, _, _, normal_number in _ROSTER
        for number in (recruitment_number(name.lower(), normal_number, campaign),)
        if number is not None
    }
    for campaign in CAMPAIGNS
}

RECRUITMENT = {
    campaign: {
        name.lower(): number
        for name, _, _, normal_number in _ROSTER
        for number in (recruitment_number(name.lower(), normal_number, campaign),)
        if number is not None
    }
    for campaign in CAMPAIGNS
}


def _build_characters():
    partners = {name.lower(): [] for name, *_ in _ROSTER}
    for recipient, source, *_ in SUPPORT_ROWS:
        if source not in partners[recipient]:
            partners[recipient].append(source)
        if recipient not in partners[source]:
            partners[source].append(recipient)
    return tuple(
        Character(
            name.lower(), name, "",
            tuple(f"{campaign}:{RECRUITMENT[campaign][name.lower()]}" for campaign in CAMPAIGNS
                  if name.lower() in RECRUITMENT[campaign]),
            tuple(partners[name.lower()]),
            is_lord=name == "Marth",
            recruitment_requirement=_REQUIREMENTS.get(name.lower(), ""),
        )
        for name, *_ in _ROSTER
    )


CHARACTERS = _build_characters()
CLASS_PROFILES = tuple(CharacterClassProfile(name.lower(), class_id, reclass_set)
                       for name, class_id, reclass_set, _ in _ROSTER)

CHAPTERS = tuple(
    Chapter(
        f"{campaign}:{number}", number, name, campaign,
        route_choice_id="nagi" if number == "24x" else None,
        optional=number in GAIDEN_RECRUITS,
        requirement=_REQUIREMENTS.get(GAIDEN_RECRUITS.get(number, ""), ""),
        available_character_ids=tuple(
            name.lower() for name, *_ in _ROSTER
            if name.lower() in FIRST_PLAYABLE[campaign]
            and CHAPTER_ORDER[FIRST_PLAYABLE[campaign][name.lower()]] <= CHAPTER_ORDER[number]
        ),
    )
    for campaign in CAMPAIGNS
    for number, name in _CHAPTER_NAMES
    if campaign == "normal" or not number.startswith("p")
)
