"""Promotion graph, finite legal class paths, and learned magic."""

from ...drafting.result import ClassAssignment, ValentiaClassPath, ValentiaClassStep, ValentiaSpell
from ...models import CharacterClassProfile, UnitClass
from .data import FEMALE, LORDS, UNITS


MALE_BRANCHES = ("mercenary", "soldier", "archer", "cavalier", "mage-m")
FEMALE_BRANCHES = ("cavalier", "pegasus-knight", "cleric", "mage-f")
LINES = (
    (("mercenary", "myrmidon", "dread-fighter", "yasha"), (7, 10, 20)),
    (("soldier", "knight", "baron", "spartan"), (7, 10, 20)),
    (("archer", "sniper", "bow-knight", "oliphantier"), (7, 10, 20)),
    (("cavalier", "paladin", "gold-knight", "skogul"), (7, 10, 20)),
    (("mage-m", "sage", "guru"), (12, 20)),
    (("mage-f", "priestess", "enchantress"), (14, 20)),
    (("cleric", "saint", "exemplar"), (12, 20)),
    (("pegasus-knight", "falcon-knight", "harrier"), (12, 20)),
    (("fighter", "hero", "conqueror"), (1, 20)),
    (("celica-priestess", "princess", "rigain"), (1, 20)),
)
PROMOTIONS = {source: (target, level) for line, levels in LINES
              for source, target, level in zip(line, line[1:], levels)}
OVERCLASSES = {line[-1] for line, _ in LINES}
CANON = {name.lower(): canon for name, _, canon, _, _ in UNITS}


def _build_classes():
    classes = [UnitClass("villager-m", "Villager (M)", "villager", "trainee",
                         branching_promotion_class_ids=MALE_BRANCHES),
               UnitClass("villager-f", "Villager (F)", "villager", "trainee",
                         branching_promotion_class_ids=FEMALE_BRANCHES)]
    names = {"mage-m": "Mage (M)", "mage-f": "Mage (F)", "celica-priestess": "Priestess (Celica)"}
    for line, _ in LINES:
        for index, class_id in enumerate(line):
            tier = "overclass" if class_id in OVERCLASSES else ("base", "advanced", "third")[index]
            classes.append(UnitClass(class_id, names.get(class_id, class_id.replace("-", " ").title()),
                                     line[0], tier, promotion_class_id=PROMOTIONS.get(class_id, ("", 0))[0]))
    return tuple(classes)


CLASSES = _build_classes()
CLASS_PROFILES = tuple(CharacterClassProfile(unit, canon) for unit, canon in CANON.items())

# Personal spell lists are specific to a magic class line. Values are the
# levels in its base and promoted classes as displayed in the game data.
MAGE = {
    "gray": (("Fire", 1), ("Sagittae", 9), ("Thunder", 10)),
    "tobin": (("Fire", 1), ("Excalibur", 6)),
    "kliff": (("Fire", 1), ("Thunder", 4), ("Excalibur", 9), ("Sagittae", 15)),
    "luthier": (("Fire", 1), ("Excalibur", 1), ("Thunder", 10), ("Sagittae", 15)),
    "delthea": (("Fire", 1), ("Aura", 1), ("Seraphim", 11), ("Ragnarok", 16)),
    "faye": (("Fire", 1), ("Seraphim", 8), ("Sagittae", 12)),
    "mae": (("Fire", 1), ("Thunder", 1), ("Aura", 9), ("Seraphim", 14)),
    "boey": (("Fire", 1), ("Thunder", 3), ("Sagittae", 12), ("Excalibur", 18)),
    "saber": (("Fire", 1), ("Seraphim", 5)),
    "kamui": (("Fire", 1), ("Excalibur", 7)),
    "atlas": (("Fire", 1), ("Sagittae", 8)),
    "jesse": (("Fire", 1), ("Excalibur", 2), ("Thunder", 9)),
    "sonya": (("Fire", 1), ("Thunder", 1), ("Excalibur", 1)),
    "deen": (("Fire", 1), ("Sagittae", 3)),
    "nomah": (("Fire", 1), ("Thunder", 1), ("Excalibur", 1), ("Sagittae", 1)),
    "conrad": (("Fire", 1), ("Thunder", 1), ("Excalibur", 1), ("Sagittae", 1)),
}
MAGE_PROMOTED = {
    "tobin": (("Physic", 5),), "kliff": (("Aura", 5),),
    "delthea": (("Rewarp", 10),), "faye": (("Freeze", 6),),
    "mae": (("Silence", 6),), "saber": (("Physic", 5),),
    "kamui": (("Freeze", 5),), "atlas": (("Rescue", 4),),
    "sonya": (("Rewarp", 5), ("Entrap", 10)), "deen": (("Silence", 5),),
}
CLERIC = {
    "silque": (("Warp", 7), ("Expel", 14), ("Invoke Dread", 18)),
    "faye": (("Physic", 6), ("Rescue", 10)),
    "genny": (("Invoke Soldier", 4), ("Physic", 8), ("Expel", 12)),
    "tatiana": (("Fortify", 4), ("Invoke Pegasus", 7), ("Warp", 8)),
}
SAINT = {
    "faye": (("Anew", 14),), "delthea": (("Rewarp", 10),),
    "mae": (("Silence", 6),), "sonya": (("Rewarp", 5), ("Entrap", 10)),
}
OVERCLASS_SPELLS = {
    "harrier": ("Fire",), "enchantress": ("Mire", "Death"),
    "exemplar": ("Ward", "Restore"), "guru": ("Lemegeton",), "rigain": ("Aura",),
}


def _spell_list(unit, steps):
    ids = {step.class_id for step in steps}
    spells = []

    def add(class_id, entries):
        promotion, minimum = PROMOTIONS.get(class_id, ("", 0))
        for name, level in entries:
            early = promotion in ids and minimum > 1 and level > minimum
            spells.append(ValentiaSpell(class_id, name, level, promotion if early else "",
                                        level - minimum + 1 if early else None))

    for base, promoted in (("mage-m", "sage"), ("mage-f", "priestess")):
        if ids & {base, promoted}:
            entries = MAGE.get(unit, (("Fire", 1), ("Thunder", 8)))
            add(base if base in ids else promoted, entries)
            if promoted in ids:
                add(promoted, (("Recover", 1),) + MAGE_PROMOTED.get(unit, ()))
    if ids & {"cleric", "saint"}:
        if unit == "tatiana":
            if "cleric" in ids:
                add("cleric", (("Physic", 1), ("Nosferatu", 1)))
            add("saint", (("Physic", 1), ("Nosferatu", 1)) + CLERIC[unit] + (("Seraphim", 1),))
        else:
            add("cleric", (("Recover", 1), ("Nosferatu", 1)) + CLERIC.get(unit, ()))
            if "saint" in ids:
                add("saint", (("Seraphim", 1),) + SAINT.get(unit, ()))
    if "celica-priestess" in ids:
        add("celica-priestess", (("Fire", 1), ("Seraphim", 5), ("Thunder", 8),
                                ("Recover", 9), ("Excalibur", 15), ("Ragnarok", 20)))
    for step in steps:
        add(step.class_id, tuple((spell, 1) for spell in OVERCLASS_SPELLS.get(step.class_id, ())))
    return tuple(spells)


def _forward(start, options):
    steps = []
    while start in PROMOTIONS:
        target, level = PROMOTIONS[start]
        if target in OVERCLASSES and not options.include_overclasses:
            break
        act = 4 if start == "fighter" else 3 if start == "celica-priestess" else 0
        method = "story" if act else "overclass" if target in OVERCLASSES else "promotion"
        steps.append(ValentiaClassStep(target, method, level, act))
        start = target
    return tuple(steps)


def _branches(unit):
    return FEMALE_BRANCHES if unit in FEMALE else MALE_BRANCHES


def _paths(unit, options):
    canon = CANON[unit]
    initial = (ValentiaClassStep(canon, "recruitment"),)
    villager = "villager-f" if unit in FEMALE else "villager-m"
    branches = _branches(unit)
    if canon == villager:
        paths = [(initial + (ValentiaClassStep(branch, "promotion", 3),) + _forward(branch, options), 0)
                 for branch in branches]
    else:
        paths = [(initial + _forward(canon, options), 0)]
        if unit not in LORDS and options.pitchfork_count:
            reset = initial + (ValentiaClassStep(villager, "pitchfork"),)
            paths.extend((reset + (ValentiaClassStep(branch, "promotion", 3),) + _forward(branch, options), 1)
                         for branch in branches)
    if options.allow_dread_fighter_loop:
        loops = []
        for path, cost in paths:
            for i, step in enumerate(path):
                if step.class_id == "dread-fighter":
                    reset = path[:i + 1] + (ValentiaClassStep(villager, "dread-fighter-loop", 10),)
                    loops.extend((reset + (ValentiaClassStep(branch, "promotion", 3),) + _forward(branch, options), cost)
                                 for branch in branches)
                    break
        paths.extend(loops)
    if options.include_overclasses:
        paths.extend((path[:-1], cost) for path, cost in tuple(paths) if path[-1].class_id in OVERCLASSES)
    return paths


def assign_classes(ids, options, rng):
    assignments, details = [], []
    remaining = options.pitchfork_count
    order = sorted(ids)
    rng.shuffle(order)
    for unit in order:
        canon = CANON[unit]
        choices = ()
        if options.randomize_classes:
            path, cost = rng.choice([(path, cost) for path, cost in _paths(unit, options) if cost <= remaining])
            remaining -= cost
        else:
            path = (ValentiaClassStep(canon, "recruitment"),) + _forward(canon, options)
            if canon.startswith("villager"):
                choices = _branches(unit)
        spell_steps = path
        if choices:
            # Expose branches and their magic without choosing promotions in canon mode.
            spell_steps += tuple(step for branch in choices
                                 for step in (ValentiaClassStep(branch, "promotion", 3),) + _forward(branch, options))
        start_index = 0
        for index, step in enumerate(path):
            if step.class_id.startswith("villager") and index + 1 < len(path):
                start_index = index + 1
        assigned = path[start_index].class_id
        target = path[-1].class_id if len(path) > start_index + 1 else ""
        assignments.append(ClassAssignment(unit, canon, assigned, target,
                                           intermediate_class_ids=tuple(step.class_id for step in path[start_index + 1:-1])))
        details.append(ValentiaClassPath(unit, path, _spell_list(unit, spell_steps), choices))
    return (tuple(sorted(assignments, key=lambda item: item.character_id)),
            tuple(sorted(details, key=lambda item: item.character_id)), options.pitchfork_count - remaining)
