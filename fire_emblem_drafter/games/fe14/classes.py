"""Class families, inheritance and recruitment-tier class paths."""

from ...models import CharacterClassProfile, UnitClass
from .data import CANON, CLASS_SETS, FEMALE


PROMOTIONS = {
    "nohr-prince": ("hoshido-noble", "nohr-noble"),
    "cavalier": ("paladin", "great-knight"),
    "knight": ("general", "great-knight"),
    "fighter": ("berserker", "hero"),
    "mercenary": ("hero", "bow-knight"),
    "outlaw": ("adventurer", "bow-knight"),
    "samurai": ("swordmaster", "master-of-arms"),
    "oni-savage": ("oni-chieftain", "blacksmith"),
    "spear-fighter": ("spear-master", "basara"),
    "diviner": ("onmyoji", "basara"),
    "monk": ("great-master", "onmyoji"),
    "shrine-maiden": ("priestess", "onmyoji"),
    "sky-knight": ("falcon-knight", "kinshi-knight"),
    "archer": ("sniper", "kinshi-knight"),
    "wyvern-rider": ("wyvern-lord", "malig-knight"),
    "ninja": ("master-ninja", "mechanist"),
    "apothecary": ("merchant", "mechanist"),
    "dark-mage": ("sorcerer", "dark-knight"),
    "troubadour": ("strategist", "butler", "maid"),
    "kitsune": ("nine-tails",),
    "wolfskin": ("wolfssegner",),
    "villager": ("master-of-arms", "merchant"),
}
TALENTS = tuple(sorted(set(PROMOTIONS) - {
    "nohr-prince", "shrine-maiden", "kitsune", "wolfskin", "villager",
}))
SPECIAL = frozenset(("songstress", "dread-fighter", "dark-falcon", "lodestar",
                     "great-lord", "vanguard", "grandmaster", "ballistician", "witch"))
MALE_DLC = frozenset(("lodestar", "vanguard", "grandmaster", "ballistician"))
FEMALE_DLC = frozenset(("great-lord", "witch"))
ADVANCED = frozenset(target for targets in PROMOTIONS.values() for target in targets)
UNBORROWABLE = frozenset(("nohr-prince", "songstress", "villager", "kitsune", "wolfskin"))
PARALLEL = {
    "cavalier": "ninja", "ninja": "cavalier", "knight": "spear-fighter",
    "spear-fighter": "knight", "fighter": "oni-savage", "oni-savage": "fighter",
    "samurai": "mercenary", "mercenary": "samurai", "outlaw": "archer",
    "archer": "outlaw", "diviner": "dark-mage", "dark-mage": "diviner",
    "sky-knight": "wyvern-rider", "wyvern-rider": "sky-knight",
    "wolfskin": "outlaw", "kitsune": "apothecary", "songstress": "troubadour",
    "villager": "apothecary",
}


def innate_sets(unit, talent):
    if unit in ("corrin", "kana"):
        return ("nohr-prince", talent)
    return tuple(CLASS_SETS[unit])


def child_sets(child, parents, talent, parent_sets):
    """Inherit from the father first, using each parent's parallel classes as required."""
    result = [CLASS_SETS[child][0]]
    for parent in parents:
        source = parent_sets(parent)[:2]
        candidates = source + tuple(PARALLEL.get(family, "") for family in source)
        candidate = next((family for family in candidates
                          if family and family != "songstress" and family not in result), "")
        if candidate:
            result.append(candidate)
    # Kana's talent and Shigure's Troubadour family always occupy their second set.
    second = talent if child == "kana" else "troubadour" if child == "shigure" else ""
    if second in result[1:]:
        result.remove(second)
        result.insert(1, second)
    return tuple(result)


def borrowed_family(recipient_sets, source_sets):
    primary = source_sets[0]
    if primary == recipient_sets[0] or primary in UNBORROWABLE:
        if len(source_sets) < 2:
            return ""
        secondary = source_sets[1]
        if primary in UNBORROWABLE and secondary == recipient_sets[0]:
            return PARALLEL.get(secondary if primary == "nohr-prince" else primary, "")
        return secondary
    return primary


def canon_class(unit, female):
    canon = CANON[unit]
    return "shrine-maiden" if canon == "monk" and female else canon


def class_paths(unit, families, female, campaign):
    """A promoted recruit can access only promoted branches or special classes."""
    result = set()
    for family in families:
        if not family:
            continue
        if family == "monk" and female:
            family = "shrine-maiden"
        if family in SPECIAL:
            result.add((family, ""))
            continue
        promotions = PROMOTIONS.get(family, ())
        if family == "nohr-prince" and campaign != "revelation":
            promotions = ("hoshido-noble" if campaign == "birthright" else "nohr-noble",)
        promotions = tuple(item for item in promotions
                           if item != ("butler" if female else "maid"))
        if canon_class(unit, female) in ADVANCED:
            result.update((promotion, "") for promotion in promotions)
        else:
            result.update((family, promotion) for promotion in promotions)
    return result


def extra_classes(female, owned, dlc):
    caps = {}
    if owned >= 2 or dlc:
        caps["dread-fighter"] = 100 if dlc else 2
    if owned == 3 or dlc:
        caps["dark-falcon"] = 100 if dlc else 2
    if dlc:
        caps.update({unit: 1 if unit in ("lodestar", "great-lord") else 100
                     for unit in (FEMALE_DLC if female else MALE_DLC)})
    return caps


CLASSES = tuple(UnitClass(
    unit, unit.replace("-", " ").title(), unit,
    "advanced" if unit in ADVANCED else "special" if unit in SPECIAL else "base",
    branching_promotion_class_ids=PROMOTIONS.get(unit, ()),
) for unit in sorted(set(PROMOTIONS) | ADVANCED | SPECIAL))
CLASS_PROFILES = tuple(CharacterClassProfile(unit, canon_class(unit, unit in FEMALE),
                                             reclass_class_ids=tuple(CLASS_SETS[unit]))
                       for unit in CANON)
