"""Build map availability from recruitment order and game-specific exceptions."""

from typing import Iterable, Tuple

from ..models import Chapter, Character


def recruited_by(
    characters: Iterable[Character], chapters: Tuple[Chapter, ...], current: Chapter,
) -> Tuple[str, ...]:
    """Return the roster assuming successful recruitment at the first opportunity."""
    order = {chapter.id: index for index, chapter in enumerate(chapters)}
    by_id = {chapter.id: chapter for chapter in chapters}
    eligible = []
    for character in characters:
        for join_id in character.recruitment_chapter_ids:
            join = by_id[join_id]
            if join.campaign != current.campaign or order[join_id] > order[current.id]:
                continue
            # Alternate versions of the same map occur at the same story point.
            if join.number == current.number and join.route_choice_id != current.route_choice_id:
                continue
            eligible.append(character.id)
            break
    return tuple(eligible)
