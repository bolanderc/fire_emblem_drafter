"""Relationship conditions for inherited and borrowed class paths."""

from functools import lru_cache

from .classes import borrowed_family, child_sets, class_paths, extra_classes, innate_sets
from .data import CHILDREN, FIXED_PARENT
from .relationships import RelationshipChoice, female, friendship_allowed, marriage_allowed, pair


class ClassAccess:
    def __init__(self, solver, talent, selected, partner_seals, friendship_seals, owned, dlc):
        self.solver = solver
        self.talent = talent
        self.selected = frozenset(selected)
        self.partner_seals = partner_seals
        self.friendship_seals = friendship_seals
        self.owned = owned
        self.dlc = dlc
        self.variants = lru_cache(maxsize=None)(self.variants)
        self.paths = lru_cache(maxsize=None)(self.paths)

    def variants(self, unit):
        """Each variant contains innate families and the marriages that establish them."""
        if unit not in CHILDREN:
            return ((innate_sets(unit, self.talent), ()),)
        fixed = FIXED_PARENT[unit]
        variants = set()
        for parents in self.solver.candidates(unit):
            variable = next(parent for parent in parents if parent != fixed)
            # Only Kana can have a second-generation parent.
            for sets, ancestors in self.variants(variable):
                if parents in ancestors or any("corrin" in marriage for marriage in ancestors):
                    continue
                ordered_parents = tuple(sorted(parents, key=lambda parent: female(parent, self.solver.gender)))
                families = child_sets(unit, ordered_parents, self.talent,
                                      lambda parent: sets if parent == variable else innate_sets(parent, self.talent))
                variants.add((families, tuple(sorted(set(ancestors + (parents,))))))
        return tuple(sorted(variants))

    def paths(self, unit):
        results = {}
        is_female = female(unit, self.solver.gender)
        campaign = self.solver.campaign

        def add(families, choice):
            for path in class_paths(unit, families, is_female, campaign):
                results.setdefault(path, set()).add(choice)

        # The fixed innate class families are accessible with every legal parent pair.
        fixed_families = innate_sets(unit, self.talent)
        add(fixed_families, RelationshipChoice())
        for families, marriages in self.variants(unit):
            add(tuple(family for family in families if family not in fixed_families),
                RelationshipChoice(marriages))
        for extra in extra_classes(is_female, self.owned, self.dlc):
            add((extra,), RelationshipChoice())
        for source in sorted(self.selected - {unit}):
            spouse = self.partner_seals and marriage_allowed(campaign, self.solver.gender, unit, source)
            friend = self.friendship_seals and friendship_allowed(campaign, self.solver.gender, unit, source)
            if not (spouse or friend):
                continue
            for families, marriages in self.variants(unit):
                for source_families, source_marriages in self.variants(source):
                    family = borrowed_family(families, source_families)
                    ancestry = tuple(sorted(set(marriages + source_marriages)))
                    if spouse:
                        add((family,), RelationshipChoice(tuple(sorted(set(ancestry + (pair(unit, source),))))))
                    if friend:
                        add((family,), RelationshipChoice(ancestry, ((unit, source),)))
        return {path: ((RelationshipChoice(),) if RelationshipChoice() in choices else
                       tuple(sorted(choices, key=lambda choice: (choice.marriages, choice.friendships))))
                for path, choices in results.items()}
