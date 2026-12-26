"""Class paths constrained by permanent Emblem training and shared item stock."""

from dataclasses import replace
from ...drafting.result import EngageClassPath, EngageClassStep, EngageProficiency
from .data import CLASS_DATA
from .game import ROSTER_BY_ID, preparation_chapter
from .emblems import training_chapter

CLASSES_BY_ID = {row[0]: row for row in CLASS_DATA}
DLC_CLASSES = {"enchanter": "Mystic Satchel", "mage-cannoneer": "Mage Cannon"}
PERSONAL_CLASSES = {
    "dragon-child": "alear", "divine-dragon": "alear", "noble-cavalry": "alfred", "avenir": "alfred",
    "noble-mystical": "celine", "vidame": "celine", "lord-backup": "diamant", "successeur": "diamant",
    "lord-covert": "alcryst", "tireur-delite": "alcryst", "wing-tamer-wyvern": "ivy", "lindwurm": "ivy",
    "wing-tamer": "hortensia", "sleipnir-rider": "hortensia", "sentinel-backup": "timerra", "picket": "timerra",
    "sentinel-cavalry": "fogado", "cupido": "fogado", "dancer": "seadall", "fell-child-veyle": "veyle",
    "fell-child-nel": "nel", "fell-child-rafal": "rafal", "melusine": "zelestia",
}
CANON_PROMOTION = {
    "alear": "divine-dragon", "clanne": "mage-knight-sword", "framme": "martial-master",
    "alfred": "avenir", "boucheron": "berserker", "etie": "sniper", "celine": "vidame",
    "chloe": "griffin-knight-lance", "louis": "general-lance", "jean": "martial-master",
    "alcryst": "tireur-delite", "anna": "warrior", "citrinne": "sage", "lapis": "swordmaster",
    "amber": "paladin-lance", "diamant": "successeur", "jade": "general-axe", "ivy": "lindwurm",
    "fogado": "cupido", "timerra": "picket", "hortensia": "sleipnir-rider",
}
# Additive stock available at the start of each preparation window.
# Shops, guaranteed boss drops, and the Chapter 8 village; Anna's chest is
# included only when her paralogue is required. Unlimited from Chapter 18.
STOCK = {
    "Master Seal": {8: 1, 9: 1, 12: 4, 14: 2, 15: 2, 17: 3},
    "Second Seal": {9: 4, 12: 3, 14: 3, 15: 3, 17: 3},
}
NO_PREPARATION = (11, 22)


def weapon_requirements(class_id):
    return tuple(weapon for weapon, _ in CLASSES_BY_ID[class_id][4] if weapon not in ("other", "cannon"))


def learned_proficiencies(recruit, emblems):
    unit = recruit.character_id
    known = set(ROSTER_BY_ID[unit][5])
    learned = {}
    for emblem in emblems:
        if emblem.character_id != unit:
            continue
        for weapon, level in emblem.proficiency_bond_levels:
            if weapon in known:
                continue
            chapter = training_chapter(emblem, preparation_chapter(recruit))
            if chapter is None:
                continue
            candidate = EngageProficiency(weapon, emblem.emblem_id, level, chapter)
            old = learned.get(weapon)
            if old is None or (chapter, level, emblem.emblem_id) < (old.first_training_chapter, old.bond_level, old.emblem_id):
                learned[weapon] = candidate
    return learned


def _step(class_id, seal, minimum_level, earliest, known, learned):
    required = weapon_requirements(class_id)
    if not set(required) <= known | set(learned):
        return None
    first = max((learned[w].first_training_chapter for w in required if w not in known), default=earliest)
    first = max(earliest, first)
    if first in NO_PREPARATION:
        first += 1
    return EngageClassStep(class_id, seal, minimum_level, first, required)


def _paths(recruit, options, learned, master_first, second_first):
    unit, start = recruit.character_id, recruit.starting_class_id
    known = set(ROSTER_BY_ID[unit][5])
    tier = CLASSES_BY_ID[start][2]
    first = preparation_chapter(recruit)
    paths = {start: ()} if tier != "base" else {}
    natural = []
    if tier == "base":
        for target in CLASSES_BY_ID[start][5]:
            step = _step(target, "Master Seal", 10, max(master_first, first), known, learned)
            if step:
                paths[target] = (step,)
                natural.append(step)
    for target, _, target_tier, _, _, _ in CLASS_DATA:
        if target_tier == "base" or target in paths:
            continue
        if target in PERSONAL_CLASSES and PERSONAL_CLASSES[target] != unit:
            continue
        if target in DLC_CLASSES:
            if not options.include_xenologue_classes:
                continue
            step = _step(target, DLC_CLASSES[target], 10 if tier == "base" else 21 if tier == "special" else 1,
                         max(first, options.xenologue_cleared_after_chapter + 1), known, learned)
            if step:
                paths[target] = (step,)
            continue
        if tier == "base":
            if target_tier == "special":
                step = _step(target, "Second Seal", 10, max(second_first, first), known, learned)
                if step:
                    paths[target] = (step,)
                continue
            # Promote through a native, feasible class, then use a Second Seal.
            choices = []
            for promotion in natural:
                step = _step(target, "Second Seal", 1, max(second_first, promotion.earliest_chapter), known, learned)
                if step:
                    choices.append((promotion, step))
            if choices:
                paths[target] = min(choices, key=lambda path: (path[-1].earliest_chapter, path[0].class_id))
        else:
            step = _step(target, "Second Seal", 21 if tier == "special" and target_tier == "advanced" else 1,
                         max(second_first, first), known, learned)
            if step:
                paths[target] = (step,)
    return {goal: path for goal, path in paths.items() if not path or path[-1].earliest_chapter <= 26}


def class_path(recruit, options, emblems, rng, anna_selected=False):
    unit = recruit.character_id
    known = ROSTER_BY_ID[unit][5]
    learned = learned_proficiencies(recruit, emblems)
    master_first = 7 if anna_selected else 8
    second_first = 9
    if options.include_xenologue_recruits or options.include_xenologue_classes:
        master_first = min(master_first, options.xenologue_cleared_after_chapter + 1)
        second_first = min(second_first, options.xenologue_cleared_after_chapter + 1)
    paths = _paths(recruit, options, learned, master_first, second_first)
    final = rng.choice(sorted(paths)) if options.randomize_classes else CANON_PROMOTION.get(unit, recruit.starting_class_id)
    steps = paths[final]
    needed = {weapon for step in steps for weapon in step.proficiencies} - set(known)
    ranks = []
    innate = known[0]
    for weapon, rank in CLASSES_BY_ID[final][4]:
        if rank.endswith("+"):
            rank = "EDCBAS"["EDCBAS".index(rank[0]) + (weapon == innate)]
        ranks.append((weapon, rank))
    return EngageClassPath(unit, recruit.starting_class_id, final, known,
                           tuple(learned[weapon] for weapon in sorted(needed)), steps,
                           tuple(ranks), CLASSES_BY_ID[final][3])


def schedule_seals(paths, options, anna_selected):
    """Produce a jointly feasible schedule, delaying steps when stock is used."""
    stock = {seal: dict(additions) for seal, additions in STOCK.items()}
    if anna_selected:
        stock["Master Seal"][7] = 1
    if options.include_xenologue_recruits or options.include_xenologue_classes:
        for seal in stock:
            first = options.xenologue_cleared_after_chapter + 1
            stock[seal][first] = stock[seal].get(first, 0) + 1
    used = {seal: [] for seal in stock}
    remaining = {path.character_id: list(path.steps) for path in paths}
    scheduled = {path.character_id: [] for path in paths}
    while any(remaining.values()):
        candidates = [(max(steps[0].earliest_chapter, scheduled[unit][-1].earliest_chapter if scheduled[unit] else 0), unit)
                      for unit, steps in remaining.items() if steps]
        chapter, unit = min(candidates)
        step = remaining[unit].pop(0)
        if step.seal in stock:
            # Reserve the earliest remaining copy. Budget is cumulative.
            while chapter < 18 and sum(qty for n, qty in stock[step.seal].items() if n <= chapter) <= sum(
                    n <= chapter for n in used[step.seal]):
                chapter += 1
            if chapter in NO_PREPARATION:
                chapter += 1
            used[step.seal].append(chapter)
        elif chapter in NO_PREPARATION:
            chapter += 1
        scheduled[unit].append(replace(step, earliest_chapter=chapter))
    return tuple(replace(path, steps=tuple(scheduled[path.character_id])) for path in paths)
