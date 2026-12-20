"""Finite search for a set of slots covering all required maps."""

import random
from typing import FrozenSet, Iterable, Optional, Set, Tuple


def covering_slots(
    requirements: Iterable[Set[str]], already_selected: Set[str], budget: int,
    rng: random.Random,
) -> Optional[Set[str]]:
    return covering_quota_slots(
        ((options, 1) for options in requirements), already_selected, budget, rng
    )


def covering_quota_slots(
    requirements: Iterable[Tuple[Set[str], int]], already_selected: Set[str],
    budget: int, rng: random.Random,
) -> Optional[Set[str]]:
    """Select distinct slots satisfying each minimum count within the budget."""
    # Identical requirements occur frequently, e.g. during the postlude.
    remaining = tuple(dict.fromkeys(
        (frozenset(options - already_selected), count - len(options & already_selected))
        for options, count in requirements if len(options & already_selected) < count
    ))
    failed = set()

    def search(
        uncovered: Tuple[Tuple[FrozenSet[str], int], ...], slots_left: int,
    ) -> Optional[Set[str]]:
        if not uncovered:
            return set()
        if any(count > min(slots_left, len(options)) for options, count in uncovered):
            return None
        state = (uncovered, slots_left)
        if state in failed:
            return None
        # Branch on the requirement with the least spare capacity. Every
        # selected slot reduces at least one unmet quota.
        candidates = sorted(min(uncovered, key=lambda item: len(item[0]) - item[1])[0])
        rng.shuffle(candidates)
        for slot in candidates:
            next_requirements = tuple(
                (options - {slot}, count - int(slot in options))
                for options, count in uncovered if count > int(slot in options)
            )
            result = search(next_requirements, slots_left - 1)
            if result is not None:
                return result | {slot}
        failed.add(state)
        return None

    return search(remaining, budget)
