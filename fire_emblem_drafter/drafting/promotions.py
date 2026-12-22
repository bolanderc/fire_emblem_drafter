"""Seeded promotion paths for games without recruitment-tier reclassing."""

import random

from .result import ClassAssignment


def assign_promotions(game, options, entries):
    if not game.class_profiles:
        return ()

    catalog = {unit_class.id: unit_class for unit_class in game.classes}
    selected_ids = {character.id for entry in entries for character in entry.characters}
    locked_classes = frozenset()
    if game.id == "fe8" and not options.both_routes_cleared:
        from ..games.fe8.classes import SUPER_TRAINEE_CLASS_IDS
        locked_classes = SUPER_TRAINEE_CLASS_IDS

    rng = random.Random(options.seed)
    randomize_classes = getattr(options, "randomize_classes", False)
    assignments = []
    for profile in game.class_profiles:
        if profile.character_id not in selected_ids:
            continue
        current = catalog[profile.canon_class_id]
        choices = current.promotion_choices if profile.promotion_override is None else profile.promotion_override
        path = []
        weapon = ""
        while choices:
            choices = tuple(choice for choice in choices if choice not in locked_classes)
            if not choices or (len(choices) > 1 and not randomize_classes):
                break
            next_class = choices[0] if len(choices) == 1 else rng.choice(choices)
            if randomize_classes and current.promotion_weapon_choices:
                weapon = rng.choice(current.promotion_weapon_choices)
            path.append(next_class)
            current = catalog[next_class]
            choices = current.promotion_choices
        assignments.append(ClassAssignment(
            profile.character_id, profile.canon_class_id, profile.canon_class_id,
            promotion_class_id=path[-1] if path else "",
            intermediate_class_ids=tuple(path[:-1]), promotion_weapon_type=weapon,
        ))

    return tuple(assignments)
