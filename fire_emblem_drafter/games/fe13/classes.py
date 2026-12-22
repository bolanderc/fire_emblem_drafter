"""Recruitment classes, promotion paths, inherited classes and Pair Up bonuses."""

from functools import lru_cache

from ...models import CharacterClassProfile, UnitClass
from ...drafting.result import PairUpClassBonus
from .data import BY_ID, MAIDEN, gender_of


# Base classes and their promotion destinations, with gender-specific priest classes.
PROMOTIONS = {
    "lord": ("great-lord",), "tactician": ("grandmaster",),
    "cavalier": ("paladin", "great-knight"), "knight": ("general", "great-knight"),
    "myrmidon": ("swordmaster", "assassin"), "thief": ("assassin", "trickster"),
    "barbarian": ("berserker", "warrior"), "fighter": ("warrior", "hero"),
    "mercenary": ("hero", "bow-knight"), "archer": ("sniper", "bow-knight"),
    "pegasus-knight": ("falcon-knight", "dark-flier"), "wyvern-rider": ("wyvern-lord", "griffon-rider"),
    "mage": ("sage", "dark-knight"), "dark-mage": ("sorcerer", "dark-knight"),
    "priest": ("sage", "war-monk"), "cleric": ("sage", "war-cleric"),
    "troubadour": ("valkyrie", "war-cleric"),
}
SPECIAL = frozenset(("villager", "dancer", "taguel", "manakete", "conqueror", "dread-fighter", "bride"))
DLC_CLASSES = {"male": "dread-fighter", "female": "bride"}
MALE_ONLY = frozenset(("fighter", "barbarian", "villager", "priest", "dread-fighter"))
FEMALE_ONLY = frozenset(("pegasus-knight", "troubadour", "cleric", "dancer", "bride"))


CLASSES = tuple(UnitClass(unit, unit.replace("-", " ").title(), unit, "base",
                          promotion_class_id=choices[0] if len(choices) == 1 else "",
                          branching_promotion_class_ids=choices if len(choices) > 1 else ())
                for unit, choices in PROMOTIONS.items()) + tuple(
    UnitClass(unit, unit.replace("-", " ").title(), unit, "advanced")
    for unit in sorted({target for choices in PROMOTIONS.values() for target in choices})
) + tuple(UnitClass(unit, unit.replace("-", " ").title(), unit, "special") for unit in sorted(SPECIAL))
CLASS_PROFILES = tuple(CharacterClassProfile(unit, row[3], reclass_class_ids=row[5]) for unit, row in BY_ID.items())


def standard_classes(gender):
    forbidden = FEMALE_ONLY if gender == "male" else MALE_ONLY
    return set(PROMOTIONS) - {"lord"} - forbidden


def recruitment_class(unit, parents=()):
    if unit != "morgan" or not parents:
        return BY_ID[unit][3]
    partner = next(parent for parent in parents if parent != "robin")
    if partner in ("chrom", "lucina", "olivia", "walhart"):
        return "tactician"
    return BY_ID[partner][5][0]


# Fixed children already carry the appropriate classes from their fixed parent.
# These are the variable-parent substitutions where the opposite gender cannot
# inherit the parent's normal base class (including Olivia and Panne exceptions).
FEMALE_SUBSTITUTIONS = {
    "vaike": {"fighter": "knight", "barbarian": "mercenary"},
    "gaius": {"fighter": "pegasus-knight"},
    "donnel": {"fighter": "pegasus-knight", "villager": "troubadour"},
    "gregor": {"barbarian": "troubadour"}, "henry": {"barbarian": "troubadour"},
}
MALE_SUBSTITUTIONS = {
    "lissa": {"pegasus-knight": "myrmidon", "troubadour": "barbarian"},
    "miriel": {"troubadour": "barbarian"},
    "maribelle": {"pegasus-knight": "cavalier", "troubadour": "priest"},
    "panne": {"wyvern-rider": "barbarian"},
    "cherche": {"troubadour": "fighter", "cleric": "priest"},
    "olivia": {"pegasus-knight": "mercenary", "dancer": "barbarian"},
}


@lru_cache(maxsize=4096)
def base_classes(unit, avatar_gender, parents=(), dlc=False, grandparents=()):
    gender = gender_of(unit, avatar_gender)
    if unit in ("robin", "morgan") or "robin" in parents:
        classes = standard_classes(gender) | set(BY_ID[unit][5])
    else:
        classes = set(BY_ID[unit][5])
    for parent in parents:
        if parent in (MAIDEN, "robin"):
            continue
        substitutions = (FEMALE_SUBSTITUTIONS if gender == "female" else MALE_SUBSTITUTIONS).get(parent, {})
        for base in BY_ID[parent][5]:
            inherited = substitutions.get(base, base)
            if inherited == "priest" and gender == "female":
                inherited = "cleric"
            elif inherited == "cleric" and gender == "male":
                inherited = "priest"
            if inherited in PROMOTIONS and inherited != "lord":
                classes.add(inherited)
            elif inherited == "villager" or (unit == "morgan" and inherited in ("taguel", "manakete")):
                classes.add(inherited)
    if unit == "morgan" and grandparents:
        spouse = next(parent for parent in parents if parent != "robin")
        classes.update(set(base_classes(spouse, avatar_gender, grandparents)) & {"villager", "taguel", "manakete"})
    forbidden = FEMALE_ONLY if gender == "male" else MALE_ONLY
    classes.difference_update(forbidden)
    if dlc:
        classes.add(DLC_CLASSES[gender])
    return tuple(sorted(classes))


def class_paths(unit, avatar_gender, parents=(), dlc=False, grandparents=()):
    return tuple((base, promotion) for base in base_classes(unit, avatar_gender, parents, dlc, grandparents)
                 for promotion in PROMOTIONS.get(base, ("",)))


def accessible_classes(unit, avatar_gender, parents=(), dlc=False, grandparents=()):
    return tuple(sorted({class_id for path in class_paths(unit, avatar_gender, parents, dlc, grandparents)
                         for class_id in path if class_id} | {recruitment_class(unit, parents)}))


# Str/Mag/Skl/Spd/Lck/Def/Res/Mov, from Serenes Forest's Pair Up class table.
_PAIR_UP = {
    "lord": (0,0,0,3,3,0,0,0), "great-lord": (0,0,0,4,4,0,0,0),
    "tactician": (1,1,2,2,0,0,0,0), "grandmaster": (2,2,2,2,0,0,0,0),
    "cavalier": (2,0,1,1,0,2,0,0), "paladin": (2,0,2,2,0,2,0,0),
    "great-knight": (3,0,0,0,0,3,0,1), "knight": (2,0,0,0,0,4,0,0), "general": (3,0,0,0,0,5,0,0),
    "myrmidon": (0,0,0,4,2,0,0,0), "swordmaster": (0,0,0,5,3,0,0,0),
    "mercenary": (0,0,2,3,0,1,0,0), "hero": (0,0,3,3,0,2,0,0),
    "fighter": (4,0,0,0,0,2,0,0), "warrior": (5,0,0,0,0,3,0,0),
    "barbarian": (4,0,0,2,0,0,0,0), "berserker": (5,0,0,3,0,0,0,0),
    "archer": (2,0,2,0,0,2,0,0), "sniper": (3,0,3,0,0,2,0,0), "bow-knight": (0,0,3,3,0,0,0,1),
    "thief": (0,0,2,2,0,0,0,1), "assassin": (2,0,2,4,0,0,0,0), "trickster": (0,2,1,3,0,0,0,1),
    "pegasus-knight": (0,0,0,3,0,0,3,0), "falcon-knight": (0,0,0,4,0,0,4,0), "dark-flier": (0,3,0,3,0,0,2,0),
    "wyvern-rider": (3,0,0,0,0,3,0,0), "wyvern-lord": (4,0,0,0,0,4,0,0), "griffon-rider": (3,0,0,0,1,2,0,1),
    "mage": (0,4,2,0,0,0,0,0), "sage": (0,4,2,0,0,0,2,0),
    "dark-mage": (0,3,0,0,0,3,0,0), "sorcerer": (0,3,0,0,0,2,3,0), "dark-knight": (0,2,0,0,0,3,1,1),
    "priest": (0,2,0,0,2,0,2,0), "cleric": (0,2,0,0,2,0,2,0),
    "war-monk": (2,2,0,0,2,0,2,0), "war-cleric": (2,2,0,0,2,0,2,0),
    "troubadour": (0,2,0,1,0,0,3,0), "valkyrie": (0,3,0,2,0,0,3,0),
    "villager": (0,0,3,0,3,0,0,0), "dancer": (0,0,0,3,3,0,0,0),
    "taguel": (3,0,2,3,0,0,0,0), "manakete": (2,2,0,0,0,2,2,0),
    "conqueror": (2,0,0,2,0,2,0,1), "dread-fighter": (3,1,0,1,0,0,3,0), "bride": (0,2,0,2,2,0,2,0),
}


def pair_up_bonus(class_id, rank="", stats=None):
    """Pair Up bonus from class and rank, plus optional seven raw combat stats."""
    ranks = {"": 0, "C": 1, "B": 1, "A": 2, "S": 2}
    if rank not in ranks or class_id not in _PAIR_UP:
        raise ValueError("Unknown Pair Up class or support rank")
    if stats is None:
        stats = (0,) * 7
    if len(stats) != 7 or any(value < 0 for value in stats):
        raise ValueError("Pair Up requires seven nonnegative raw stats")
    raw = _PAIR_UP[class_id]
    return tuple(value + (ranks[rank] if value else 0) + min(3, stat // 10)
                 for value, stat in zip(raw[:7], stats)) + (raw[7],)


def pair_up_class_bonuses(class_ids):
    return tuple(PairUpClassBonus(class_id, _PAIR_UP[class_id]) for class_id in sorted(set(class_ids)))
