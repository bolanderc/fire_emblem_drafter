"""Finite search for a set of slots covering all required maps."""

import random
from typing import FrozenSet, Iterable, Optional, Set, Tuple


def covering_slots(
    requirements: Iterable[Set[str]], already_selected: Set[str], budget: int,
    rng: random.Random,
) -> Optional[Set[str]]:
    # Identical requirements occur frequently, e.g. during the postlude.
    remaining = tuple(dict.fromkeys(
        frozenset(options) for options in requirements if not options & already_selected
    ))
    failed = set()

    def search(uncovered: Tuple[FrozenSet[str], ...], slots_left: int) -> Optional[Set[str]]:
        if not uncovered:
            return set()
        if slots_left == 0 or any(not options for options in uncovered):
            return None
        state = (uncovered, slots_left)
        if state in failed:
            return None
        # Branch on the map with the fewest candidates. Every selected slot
        # removes at least one requirement, so the search always terminates.
        candidates = sorted(min(uncovered, key=len))
        rng.shuffle(candidates)
        for slot in candidates:
            result = search(tuple(options for options in uncovered if slot not in options), slots_left - 1)
            if result is not None:
                return result | {slot}
        failed.add(state)
        return None

    return search(remaining, budget)
