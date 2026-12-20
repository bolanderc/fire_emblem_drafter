"""Shadow Dragon class families and preparation-time class caps."""

from ...drafting.result import ClassAssignment
from ...models import UnitClass
from .data import AFTER_MAP, CHAPTER_ORDER, FIRST_PLAYABLE

MALE_A = ("male-a",)
MALE_B = ("male-b",)
FEMALE = ("female",)
SHARED_A = ("male-a", "female")

# Base and advanced units share the same class-family capacity. A male
# Dracoknight is available through reclassing even without a male base flier.
CLASSES = (
    UnitClass("cavalier", "Cavalier", "cavalier", "base", MALE_A, "paladin"),
    UnitClass("paladin", "Paladin", "cavalier", "advanced", SHARED_A),
    UnitClass("pegasus-knight", "Pegasus Knight", "flying", "base", FEMALE, "dracoknight"),
    UnitClass("dracoknight", "Dracoknight", "flying", "advanced", SHARED_A),
    UnitClass("archer", "Archer", "archer", "base", SHARED_A, "sniper"),
    UnitClass("sniper", "Sniper", "archer", "advanced", SHARED_A),
    UnitClass("myrmidon", "Myrmidon", "myrmidon", "base", SHARED_A, "swordmaster"),
    UnitClass("swordmaster", "Swordmaster", "myrmidon", "advanced", SHARED_A),
    UnitClass("mage", "Mage", "mage", "base", SHARED_A, "sage"),
    UnitClass("sage", "Sage", "mage", "advanced", SHARED_A),
    UnitClass("curate", "Curate", "healer", "base", MALE_A, "bishop"),
    UnitClass("cleric", "Cleric", "healer", "base", FEMALE, "bishop"),
    UnitClass("bishop", "Bishop", "healer", "advanced", SHARED_A),
    UnitClass("knight", "Knight", "knight", "base", MALE_B, "general"),
    UnitClass("general", "General", "knight", "advanced", MALE_B),
    UnitClass("mercenary", "Mercenary", "mercenary", "base", MALE_B, "hero"),
    UnitClass("hero", "Hero", "mercenary", "advanced", MALE_B),
    UnitClass("fighter", "Fighter", "fighter", "base", MALE_B, "warrior"),
    UnitClass("warrior", "Warrior", "fighter", "advanced", MALE_B),
    UnitClass("hunter", "Hunter", "hunter", "base", MALE_B, "horseman"),
    UnitClass("horseman", "Horseman", "hunter", "advanced", MALE_B),
    UnitClass("pirate", "Pirate", "pirate", "base", MALE_B, "berserker"),
    UnitClass("berserker", "Berserker", "pirate", "advanced", MALE_B),
    UnitClass("dark-mage", "Dark Mage", "dark-mage", "base", MALE_B, "sorcerer"),
    UnitClass("sorcerer", "Sorcerer", "dark-mage", "advanced", MALE_B),
    UnitClass("lord", "Lord", "lord", "special"),
    UnitClass("thief", "Thief", "thief", "special"),
    UnitClass("ballistician", "Ballistician", "ballistician", "special"),
    UnitClass("manakete", "Manakete", "manakete", "special"),
    UnitClass("freelancer", "Freelancer", "freelancer", "special"),
)

FAMILIES = (
    "flying", "cavalier", "knight", "archer", "mercenary", "myrmidon",
    "fighter", "hunter", "pirate", "dark-mage", "mage", "healer",
)

# The published preparation limits include potential recruits on alternate
# routes and gaidens, independently of whether the player recruited them.
# Each row applies from the specified map until the next row.
_CAP_ROWS = (
    ("4", (2, 4, 2, 3, 2, 2, 4, 2, 2, 1, 1, 3)),
    ("5", (2, 5, 2, 3, 2, 2, 4, 2, 2, 1, 2, 3)),
    ("6", (2, 8, 2, 3, 2, 2, 4, 4, 2, 1, 3, 3)),
    ("7", (2, 8, 2, 3, 2, 3, 4, 4, 2, 1, 3, 3)),
    ("9", (2, 8, 3, 3, 3, 4, 4, 4, 2, 1, 3, 3)),
    ("10", (2, 8, 3, 4, 3, 4, 4, 4, 2, 1, 3, 3)),
    ("11", (3, 8, 3, 4, 3, 4, 4, 4, 2, 1, 3, 4)),
    ("12", (3, 8, 3, 4, 3, 4, 4, 4, 2, 1, 4, 4)),
    ("12x", (3, 9, 5, 5, 3, 4, 4, 4, 2, 1, 4, 5)),
    ("13", (3, 9, 6, 5, 3, 4, 4, 4, 2, 1, 4, 5)),
    ("14", (3, 9, 6, 5, 4, 4, 4, 4, 2, 1, 4, 5)),
    ("15", (5, 9, 6, 5, 4, 4, 4, 4, 2, 1, 4, 5)),
    ("17", (5, 10, 6, 5, 5, 4, 4, 4, 2, 1, 4, 5)),
    ("18", (5, 10, 6, 5, 5, 4, 4, 4, 2, 2, 4, 5)),
    ("19", (6, 10, 6, 5, 5, 4, 4, 4, 2, 2, 4, 5)),
    ("20x", (6, 10, 7, 5, 5, 4, 4, 4, 2, 2, 4, 5)),
    ("21", (6, 10, 7, 5, 5, 4, 5, 4, 2, 2, 4, 5)),
    ("24", (6, 10, 7, 5, 5, 4, 5, 4, 2, 2, 4, 6)),
)


def family_limits(number):
    """Class-family capacities at a chapter's preparation screen."""
    index = CHAPTER_ORDER[number]
    for first, caps in reversed(_CAP_ROWS):
        if CHAPTER_ORDER[first] <= index:
            return dict(zip(FAMILIES, caps))
    return {}


def _matching(candidates, rng):
    """Assign every unit one distinct capacity slot using augmenting paths."""
    owners = {}
    units = sorted(candidates)
    rng.shuffle(units)
    ordered = {unit: sorted(candidates[unit]) for unit in units}
    for choices in ordered.values():
        rng.shuffle(choices)

    def augment(unit, visited):
        for slot in ordered[unit]:
            if slot in visited:
                continue
            visited.add(slot)
            if slot not in owners or augment(owners[slot], visited):
                owners[slot] = unit
                return True
        return False

    for unit in units:
        if not augment(unit, set()):
            return None
    return {unit: slot for slot, unit in owners.items()}


def _first_preparation(character_id, campaign, reachable):
    first = FIRST_PLAYABLE[campaign][character_id]
    # Units ready before Chapter 4, and Elice who joins before the Chapter
    # 24 preparations, can change class immediately at that preparation.
    ready_before_map = character_id == "elice" or character_id in AFTER_MAP
    threshold = max(CHAPTER_ORDER["4"], CHAPTER_ORDER[first] + int(not ready_before_map))
    return next((number for number in reachable if CHAPTER_ORDER[number] >= threshold), None)


def assign_classes(game, selected, campaign, reachable, randomize, rng):
    catalog = {unit_class.id: unit_class for unit_class in game.classes}
    profiles = {profile.character_id: profile for profile in game.class_profiles}
    reachable = sorted(set(reachable), key=CHAPTER_ORDER.__getitem__)
    preparations = {
        unit: _first_preparation(unit, campaign, reachable) if profiles[unit].reclass_set else None
        for unit in selected
    }
    assignments = {}
    if randomize:
        # A capacity slot is numbered within its family. At a character's
        # first preparation only slots already unlocked are eligible.
        candidates = {}
        for unit, preparation in preparations.items():
            if preparation is None:
                continue
            profile = profiles[unit]
            canon = catalog[profile.canon_class_id]
            caps = family_limits(preparation)
            candidates[unit] = {
                (unit_class.family_id, number)
                for unit_class in game.classes
                if unit_class.tier == canon.tier and profile.reclass_set in unit_class.reclass_sets
                for number in range(caps[unit_class.family_id])
            }
        matching = _matching(candidates, rng)
        if matching is None:
            raise ValueError("No legal class assignment fits the chapter-specific capacities")
        for unit, (family, _) in matching.items():
            profile = profiles[unit]
            choices = [
                unit_class for unit_class in game.classes
                if unit_class.family_id == family
                and unit_class.tier == catalog[profile.canon_class_id].tier
                and profile.reclass_set in unit_class.reclass_sets
            ]
            assignments[unit] = choices[0]

    return tuple(
        ClassAssignment(
            unit, profiles[unit].canon_class_id,
            assignments.get(unit, catalog[profiles[unit].canon_class_id]).id,
            assignments.get(unit, catalog[profiles[unit].canon_class_id]).promotion_class_id,
            f"{campaign}:{preparations[unit]}" if preparations[unit] else "",
        )
        for unit in profiles if unit in selected
    )
