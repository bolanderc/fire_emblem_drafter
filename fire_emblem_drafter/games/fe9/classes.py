"""Path of Radiance recruitment classes and promotion weapon choices."""

from ...models import CharacterClassProfile, UnitClass


_PHYSICAL_WEAPONS = ("sword", "lance", "axe", "bow")
_PROMOTIONS = (
    ("ranger", "Ranger", "lord", ()),
    ("myrmidon", "Myrmidon", "swordmaster", ()),
    ("soldier", "Soldier", "halberdier", ()),
    ("fighter", "Fighter", "warrior", ()),
    ("archer", "Archer", "sniper", ()),
    ("knight", "Knight", "general", ()),
    ("pegasus-knight", "Pegasus Knight", "falcon-knight", ()),
    ("wyvern-rider", "Wyvern Rider", "wyvern-lord", ()),
    ("mage", "Mage", "sage", ("staff", "knife")),
    ("priest", "Priest", "bishop", ()),
    ("cleric", "Cleric", "valkyrie", ()),
    ("thief", "Thief", "assassin", ()),
) + tuple(
    (f"{weapon}-knight", f"{weapon.title()} Knight", "paladin",
     tuple(choice for choice in _PHYSICAL_WEAPONS if choice != weapon))
    for weapon in _PHYSICAL_WEAPONS
)

_ADVANCED_CLASSES = (
    ("lord", "Lord"), ("swordmaster", "Swordmaster"), ("halberdier", "Halberdier"),
    ("warrior", "Warrior"), ("sniper", "Sniper"), ("general", "General"),
    ("paladin", "Paladin"), ("falcon-knight", "Falcon Knight"), ("wyvern-lord", "Wyvern Lord"),
    ("sage", "Sage"), ("bishop", "Bishop"), ("valkyrie", "Valkyrie"),
    ("assassin", "Assassin"), ("berserker", "Berserker"),
    ("princess-crimea", "Princess Crimea"), ("king-daein", "King Daein"),
)
_LAGUZ_CLASSES = (
    ("cat", "Cat"), ("tiger", "Tiger"), ("lion", "Lion"), ("hawk", "Hawk"),
    ("raven", "Raven"), ("heron", "Heron"), ("red-dragon", "Red Dragon"),
    ("white-dragon", "White Dragon"),
)

CLASSES = tuple(
    UnitClass(class_id, name, class_id, "base", promotion_class_id=target, promotion_weapon_choices=weapons)
    for class_id, name, target, weapons in _PROMOTIONS
) + tuple(
    UnitClass(class_id, name, class_id, "advanced") for class_id, name in _ADVANCED_CLASSES
) + tuple(
    UnitClass(class_id, name, class_id, "special") for class_id, name in _LAGUZ_CLASSES
)

_ROSTER = {
    "ike": "ranger", "titania": "paladin", "oscar": "lance-knight", "boyd": "fighter",
    "rhys": "priest", "shinon": "sniper", "gatrie": "knight", "soren": "mage", "mia": "myrmidon",
    "ilyana": "mage", "mist": "cleric", "rolf": "archer", "marcia": "pegasus-knight",
    "lethe": "cat", "mordecai": "tiger", "volke": "thief", "kieran": "axe-knight", "brom": "knight",
    "nephenee": "soldier", "zihark": "myrmidon", "sothe": "thief", "jill": "wyvern-rider",
    "astrid": "bow-knight", "makalov": "sword-knight", "tormod": "mage", "muarim": "tiger",
    "stefan": "swordmaster", "devdan": "halberdier", "tanith": "falcon-knight", "reyson": "heron",
    "janaff": "hawk", "ulki": "hawk", "calill": "sage", "tauroneo": "general", "haar": "wyvern-lord",
    "ranulf": "cat", "bastian": "sage", "lucia": "swordmaster", "geoffrey": "paladin",
    "largo": "berserker", "elincia": "princess-crimea", "nasir": "white-dragon", "ena": "red-dragon",
    "tibarn": "hawk", "naesala": "raven", "giffca": "lion", "oliver": "bishop", "shiharam": "wyvern-lord",
    "petrine": "paladin", "bryce": "general", "ashnard": "king-daein",
}

# Volke's story promotion is unique; Sothe remains a Thief.
CLASS_PROFILES = tuple(
    CharacterClassProfile(unit, class_id, promotion_override=() if unit == "sothe" else None)
    for unit, class_id in _ROSTER.items()
)
