"""Permanent story roster and Creature Campaign recruits."""

from ...models import Character
from .supports import SUPPORT_PAIRS

# Name, affinity, recruitment on Eirika's route, recruitment on Ephraim's route.
# Multiple references record temporary appearances or alternative recruitment.
_STORY_ROSTER = (
    ("Eirika", "light", "p", "p 15"),
    ("Seth", "anima", "p", "p"),
    ("Franz", "light", "1", "1"),
    ("Gilliam", "thunder", "1", "1"),
    ("Vanessa", "anima", "1", "1"),
    ("Moulder", "anima", "1", "1"),
    ("Ross", "fire", "2", "2"),
    ("Garcia", "fire", "2", "2"),
    ("Neimi", "fire", "3", "3"),
    ("Colm", "light", "3", "3"),
    ("Artur", "ice", "4", "4"),
    ("Lute", "anima", "4", "4"),
    ("Natasha", "ice", "5", "5"),
    ("Joshua", "wind", "5", "5"),
    ("Ephraim", "fire", "5x 8 15", "5x 8"),
    ("Forde", "wind", "5x 8", "5x 8"),
    ("Kyle", "ice", "5x 8", "5x 8"),
    ("Tana", "wind", "9", "9"),
    ("Amelia", "thunder", "9 13", "9"),
    ("Innes", "ice", "10", "15"),
    ("Gerik", "thunder", "10", "13"),
    ("Tethys", "fire", "10", "13"),
    ("Marisa", "ice", "10", "12"),
    ("L'Arachel", "light", "11", "11"),
    ("Dozla", "thunder", "11", "11"),
    ("Saleh", "wind", "12", "15"),
    ("Ewan", "light", "12", "12"),
    ("Cormag", "fire", "13", "10"),
    ("Rennac", "dark", "14", "14"),
    ("Duessel", "anima", "15", "10"),
    ("Knoll", "dark", "15", "15"),
    ("Myrrh", "wind", "16", "16"),
    ("Syrene", "thunder", "17", "17"),
)

_BONUS_ROSTER = (
    ("Caellach", "thunder", "Clear floor 3 of the Tower of Valni."),
    ("Orson", "dark", "Clear floor 6 of the Tower of Valni."),
    ("Riev", "dark", "Defeat at least 200 enemies in one Tower of Valni run."),
    ("Ismaire", "wind", "Clear floor 8 of the Tower of Valni."),
    ("Selena", "thunder", "Complete the Tower of Valni three times."),
    ("Glen", "wind", "Clear floor 5 of Lagdou Ruins."),
    ("Hayden", "anima", "Defeat at least 200 enemies in one Lagdou Ruins run."),
    ("Valter", "ice", "Clear floor 7 of Lagdou Ruins."),
    ("Fado", "fire", "Clear floor 10 of Lagdou Ruins."),
    ("Lyon", "ice", "Complete Lagdou Ruins three times."),
)


def _story_character(name: str, affinity: str, eirika: str, ephraim: str) -> Character:
    character_id = name.lower().replace("'", "")
    return Character(
        id=character_id,
        name=name,
        affinity=affinity,
        recruitment_chapter_ids=tuple(
            f"{campaign}:{chapter}"
            for campaign, recruitment in (("eirika", eirika), ("ephraim", ephraim))
            for chapter in recruitment.split()
        ),
        support_partner_ids=tuple(
            second if first == character_id else first
            for first, second in SUPPORT_PAIRS
            if character_id in (first, second)
        ),
        is_lord=character_id in ("eirika", "ephraim"),
    )


STORY_CHARACTERS = tuple(_story_character(*row) for row in _STORY_ROSTER)
BONUS_CHARACTERS = tuple(
    Character(name.lower(), name, affinity, (), postlude_unlock=unlock)
    for name, affinity, unlock in _BONUS_ROSTER
)
CHARACTERS = STORY_CHARACTERS + BONUS_CHARACTERS
