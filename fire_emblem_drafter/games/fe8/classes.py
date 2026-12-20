"""Recruitment classes and legal promotion branches in Sacred Stones."""

from ...models import CharacterClassProfile, UnitClass


# Each row contains the recruitment or intermediate class and its legal next
# classes. Super trainee branches require both story routes to have been cleared.
_PROMOTIONS = (
    ("lord", "Lord", "base", ("great-lord",)),
    ("cavalier", "Cavalier", "base", ("paladin", "great-knight")),
    ("knight", "Knight", "base", ("general", "great-knight")),
    ("pegasus-knight", "Pegasus Knight", "base", ("falcon-knight", "wyvern-knight")),
    ("wyvern-rider", "Wyvern Rider", "base", ("wyvern-lord", "wyvern-knight")),
    ("priest", "Priest", "base", ("bishop", "sage")),
    ("cleric", "Cleric", "base", ("bishop", "valkyrie")),
    ("monk", "Monk", "base", ("bishop", "sage")),
    ("mage", "Mage", "base", ("sage", "mage-knight")),
    ("shaman", "Shaman", "base", ("druid", "summoner")),
    ("troubadour", "Troubadour", "base", ("valkyrie", "mage-knight")),
    ("fighter", "Fighter", "base", ("hero", "warrior")),
    ("pirate", "Pirate", "base", ("warrior", "berserker")),
    ("mercenary", "Mercenary", "base", ("hero", "ranger")),
    ("archer", "Archer", "base", ("sniper", "ranger")),
    ("thief", "Thief", "base", ("assassin", "rogue")),
    ("myrmidon", "Myrmidon", "base", ("swordmaster", "assassin")),
    ("journeyman", "Journeyman", "trainee", ("fighter", "pirate", "journeyman-2")),
    ("recruit", "Recruit", "trainee", ("cavalier", "knight", "recruit-2")),
    ("pupil", "Pupil", "trainee", ("mage", "shaman", "pupil-2")),
    ("journeyman-2", "Journeyman (2)", "base", ("hero", "journeyman-3")),
    ("recruit-2", "Recruit (2)", "base", ("paladin", "recruit-3")),
    ("pupil-2", "Pupil (2)", "base", ("sage", "pupil-3")),
)

SUPER_TRAINEE_CLASS_IDS = frozenset(("journeyman-2", "recruit-2", "pupil-2"))

_TERMINAL_CLASSES = (
    ("great-lord", "Great Lord"), ("paladin", "Paladin"),
    ("great-knight", "Great Knight"), ("general", "General"),
    ("falcon-knight", "Falcon Knight"), ("wyvern-knight", "Wyvern Knight"),
    ("wyvern-lord", "Wyvern Lord"), ("bishop", "Bishop"), ("sage", "Sage"),
    ("valkyrie", "Valkyrie"), ("mage-knight", "Mage Knight"),
    ("druid", "Druid"), ("summoner", "Summoner"), ("hero", "Hero"),
    ("warrior", "Warrior"), ("berserker", "Berserker"), ("ranger", "Ranger"),
    ("sniper", "Sniper"), ("assassin", "Assassin"), ("rogue", "Rogue"),
    ("swordmaster", "Swordmaster"), ("necromancer", "Necromancer"),
    ("journeyman-3", "Journeyman (3)"), ("recruit-3", "Recruit (3)"),
    ("pupil-3", "Pupil (3)"),
)

CLASSES = tuple(
    UnitClass(class_id, name, class_id, tier,
              promotion_class_id=choices[0] if len(choices) == 1 else "",
              branching_promotion_class_ids=choices if len(choices) > 1 else ())
    for class_id, name, tier, choices in _PROMOTIONS
) + tuple(
    UnitClass(class_id, name, class_id, "advanced") for class_id, name in _TERMINAL_CLASSES
) + (
    UnitClass("dancer", "Dancer", "dancer", "special"),
    UnitClass("manakete", "Manakete", "manakete", "special"),
)

_ROSTER = {
    "eirika": "lord", "seth": "paladin", "franz": "cavalier", "gilliam": "knight",
    "vanessa": "pegasus-knight", "moulder": "priest", "ross": "journeyman",
    "garcia": "fighter", "neimi": "archer", "colm": "thief", "artur": "monk",
    "lute": "mage", "natasha": "cleric", "joshua": "myrmidon", "ephraim": "lord",
    "forde": "cavalier", "kyle": "cavalier", "tana": "pegasus-knight", "amelia": "recruit",
    "innes": "sniper", "gerik": "mercenary", "tethys": "dancer", "marisa": "myrmidon",
    "larachel": "troubadour", "dozla": "berserker", "saleh": "sage", "ewan": "pupil",
    "cormag": "wyvern-rider", "rennac": "rogue", "duessel": "great-knight", "knoll": "shaman",
    "myrrh": "manakete", "syrene": "falcon-knight", "caellach": "hero", "orson": "paladin",
    "riev": "bishop", "ismaire": "swordmaster", "selena": "mage-knight", "glen": "wyvern-lord",
    "hayden": "ranger", "valter": "wyvern-knight", "fado": "general", "lyon": "necromancer",
}

CLASS_PROFILES = tuple(CharacterClassProfile(unit, class_id) for unit, class_id in _ROSTER.items())
