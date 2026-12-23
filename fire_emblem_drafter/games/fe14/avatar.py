"""Corrin's creation traits and their Fates support bonuses."""

import random


STATS = ("hp", "strength", "magic", "skill", "speed", "luck", "defense", "resistance")
BOON_NAMES = ("robust", "strong", "clever", "deft", "quick", "lucky", "sturdy", "calm")
BANE_NAMES = ("sickly", "weak", "dull", "clumsy", "slow", "unlucky", "fragile", "excitable")
STAT_ALIASES = dict(zip(("hp", "str", "mag", "skl", "spd", "lck", "def", "res"), STATS))
# C, B, A and S increments, grouped by boon and then bane.
# Numeric data from Serenes Forest's Pair Up table and Corrin/Stats on Fire Emblem Wiki.
GUARD_PROFILES = {
    "hp": {
        "strength": ("defense", "luck", "speed", "defense+resistance"),
        "magic": ("strength", "defense", "resistance", "luck+defense"),
        "skill": ("luck", "resistance", "speed", "defense+resistance"),
        "speed": ("strength", "defense", "defense", "defense+resistance"),
        "luck": ("resistance", "defense", "speed", "defense+resistance"),
        "defense": ("strength", "defense", "speed", "defense+resistance"),
        "resistance": ("strength", "defense", "luck", "defense+defense"),
    },
    "strength": {
        "hp": ("strength", "strength", "speed", "strength+skill"),
        "magic": ("strength", "defense", "skill", "strength+defense"),
        "skill": ("defense", "skill", "speed", "strength+resistance"),
        "speed": ("strength", "defense", "strength", "strength+resistance"),
        "luck": ("skill", "defense", "speed", "strength+resistance"),
        "defense": ("strength", "strength", "speed", "strength+skill"),
        "resistance": ("strength", "defense", "defense", "strength+strength"),
    },
    "magic": {
        "hp": ("strength", "magic", "speed", "magic+speed"),
        "strength": ("magic", "resistance", "speed", "magic+resistance"),
        "skill": ("resistance", "speed", "speed", "magic+resistance"),
        "speed": ("strength", "defense", "magic", "magic+resistance"),
        "luck": ("speed", "defense", "speed", "magic+resistance"),
        "defense": ("strength", "magic", "speed", "magic+speed"),
        "resistance": ("strength", "defense", "resistance", "magic+magic"),
    },
    "skill": {
        "hp": ("strength", "skill", "speed", "skill+defense"),
        "strength": ("skill", "strength", "speed", "skill+resistance"),
        "magic": ("strength", "defense", "defense", "strength+skill"),
        "speed": ("strength", "defense", "skill", "skill+resistance"),
        "luck": ("defense", "defense", "speed", "skill+resistance"),
        "defense": ("strength", "skill", "speed", "skill+defense"),
        "resistance": ("strength", "defense", "strength", "skill+skill"),
    },
    "speed": {
        "hp": ("strength", "speed", "speed", "speed+luck"),
        "strength": ("speed", "skill", "speed", "speed+resistance"),
        "magic": ("strength", "defense", "luck", "skill+speed"),
        "skill": ("skill", "luck", "speed", "speed+resistance"),
        "luck": ("luck", "defense", "speed", "speed+resistance"),
        "defense": ("strength", "speed", "speed", "speed+luck"),
        "resistance": ("strength", "defense", "skill", "speed+speed"),
    },
    "luck": {
        "hp": ("strength", "luck", "speed", "strength+luck"),
        "strength": ("luck", "magic", "speed", "luck+resistance"),
        "magic": ("strength", "defense", "strength", "magic+luck"),
        "skill": ("magic", "strength", "speed", "luck+resistance"),
        "speed": ("strength", "defense", "luck", "luck+resistance"),
        "defense": ("strength", "luck", "speed", "strength+luck"),
        "resistance": ("strength", "defense", "magic", "luck+luck"),
    },
    "defense": {
        "hp": ("strength", "defense", "speed", "defense+resistance"),
        "strength": ("defense", "luck", "speed", "defense+resistance"),
        "magic": ("strength", "defense", "resistance", "luck+defense"),
        "skill": ("luck", "resistance", "speed", "defense+resistance"),
        "speed": ("strength", "defense", "defense", "defense+resistance"),
        "luck": ("resistance", "defense", "speed", "defense+resistance"),
        "resistance": ("strength", "defense", "luck", "defense+defense"),
    },
    "resistance": {
        "hp": ("strength", "resistance", "speed", "magic+resistance"),
        "strength": ("resistance", "speed", "speed", "resistance+resistance"),
        "magic": ("strength", "defense", "magic", "speed+resistance"),
        "skill": ("speed", "magic", "speed", "resistance+resistance"),
        "speed": ("strength", "defense", "resistance", "resistance+resistance"),
        "luck": ("magic", "defense", "speed", "resistance+resistance"),
        "defense": ("strength", "resistance", "speed", "magic+resistance"),
    },
}

# Attack Stance stat order: hit, avoid, critical, critical avoidance.
_BOON_ATTACK = {
    "hp": (5, 0, 0, 0), "skill": (5, 0, 0, 0),
    "strength": (0, 0, 3, 0), "magic": (0, 0, 3, 0),
    "speed": (0, 5, 0, 0), "defense": (0, 5, 0, 0),
    "luck": (0, 0, 0, 5), "resistance": (0, 0, 0, 5),
}


def _trait_stat(value, names, label):
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in STATS or normalized == "random":
            return normalized
        if normalized in names:
            return STATS[names.index(normalized)]
        if normalized in STAT_ALIASES:
            return STAT_ALIASES[normalized]
    raise ValueError(f"Unknown Corrin {label}: {value!r}")


def select_traits(boon, bane, seed):
    """Select distinct stats with a seed independent of roster and class choices."""
    boon = _trait_stat(boon, BOON_NAMES, "boon")
    bane = _trait_stat(bane, BANE_NAMES, "bane")
    choices = tuple((best, worst) for best in STATS for worst in STATS
                    if best != worst and boon in ("random", best) and bane in ("random", worst))
    if not choices:
        raise ValueError("Corrin's boon and bane must be different stats")
    rng = random.Random(f"{seed}:fe14-avatar-traits" if seed is not None else None)
    return rng.choice(choices)


def avatar_increments(boon, bane):
    """Return immutable per-rank Attack and Guard Stance increments."""
    boon_bonus = _BOON_ATTACK[boon]
    attack = [(10, 0, 0, 0), (0, 5, 0, 0), (0, 0, 3, 0),
              (0, 0, 0, 5), (5, 0, 3, 0)]
    if bane in ("hp", "skill"):
        attack[4] = tuple(a + b for a, b in zip(attack[2], boon_bonus))
    elif bane in ("strength", "magic"):
        attack[2] = boon_bonus
        attack[4] = tuple(a + b for a, b in zip((5, 0, 0, 0), boon_bonus))
    elif bane in ("speed", "defense"):
        attack[1] = boon_bonus
    else:
        attack[3] = boon_bonus
    # Guard Stance stat order: strength, magic, skill, speed, luck, defense,
    # resistance, movement. Each token contributes one point at that rank.
    guard = tuple(tuple(rank.split("+").count(stat) for stat in STATS[1:] + ("movement",))
                  for rank in GUARD_PROFILES[boon][bane])
    return tuple(attack), guard
