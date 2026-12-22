"""Reachability and first usable maps for a feasible Awakening family."""

from .data import (
    AFTER_MAP, CHILDREN, DLC_MAPS, MAIDEN, MAP_ACCESS, MAP_RECRUITS,
    PARALOGUE_UNLOCK, PARALOGUES, STORY_MAPS,
)


def available_maps(solution, spotpass, dlc_maps):
    """Schedule accessible optional maps at the earliest available opportunity."""
    roster = set()
    completed = set()
    reachable = set()
    reports = {}
    parent_pairs = {child: set(solution.parents(child)) - {MAIDEN} for child in CHILDREN
                    if solution.parents(child)}

    def play(number):
        recruits = set(MAP_RECRUITS.get(number, ()))
        reports[number] = roster | (recruits - AFTER_MAP)
        roster.update(recruits)
        completed.add(number)

    def unlocked_paralogues(last_chapter):
        for number in PARALOGUES:
            if last_chapter < PARALOGUE_UNLOCK[number] or (number in PARALOGUES[17:] and not spotpass):
                continue
            recruits = MAP_RECRUITS[number]
            if recruits and recruits[0] in CHILDREN:
                parents = parent_pairs.get(recruits[0])
                if not parents or not parents <= roster:
                    continue
            if number in MAP_ACCESS and not any(set(path) <= reachable for path in MAP_ACCESS[number]):
                continue
            yield number

    for index, number in enumerate(STORY_MAPS):
        play(number)
        reachable.add(number)
        if index + 1 < len(STORY_MAPS):
            reachable.add(STORY_MAPS[index + 1])
        if not number.isdigit():
            continue
        last_chapter = int(number)
        while True:
            newly_reachable = set(unlocked_paralogues(last_chapter)) - reachable
            reachable.update(newly_reachable)
            pending = [optional for optional in PARALOGUES if optional in reachable - completed]
            if not pending:
                break
            for optional in pending:
                play(optional)
        if last_chapter == 4:
            for dlc_map in DLC_MAPS:
                if dlc_map in dlc_maps:
                    play(dlc_map)
    return reports
