"""Feasibility of assigning distinct partners using augmenting paths."""


def distinct_partners_possible(candidates):
    owners = {}

    def augment(unit, visited):
        for other in candidates[unit]:
            if other in visited:
                continue
            visited.add(other)
            if other not in owners or augment(owners[other], visited):
                owners[other] = unit
                return True
        return False

    return all(augment(unit, set()) for unit in candidates)
