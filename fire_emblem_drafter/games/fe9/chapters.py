from dataclasses import replace

from ...models import Chapter
from ..availability import recruited_by
from .characters import CHARACTERS

POSTLUDE_CAMPAIGN = "trial-maps"

_STORY_MAPS = (
    ("p", "Mercenaries"),
    ("1", "The Battle Begins"),
    ("2", "Rescue"),
    ("3", "Pirates Aground"),
    ("4", "Roadside Battle"),
    ("5", "Flight!"),
    ("6", "A Brief Diversion"),
    ("7", "Shades of Evil"),
    ("8", "Despair and Hope"),
    ("9", "Gallia"),
    ("10", "Prisoner Release"),
    ("11", "Blood Runs Red"),
    ("12", "A Strange Land"),
    ("13", "A Guiding Wind"),
    ("14", "Training"),
    ("15", "The Feral Frontier"),
    ("16", "The Atonement"),
    ("17-1", "Day Breaks"),
    ("17-2", "Day Breaks"),
    ("17-3", "Day Breaks"),
    ("17-4", "Day Breaks"),
    ("18", "Crimea Marches"),
    ("19", "Entrusted"),
    ("20", "Defending Talrega"),
    ("21", "Without a King"),
    ("22", "Solo"),
    ("23", "The Great Bridge"),
    ("24", "Battle Reunion"),
    ("25", "Strange Lands"),
    ("26", "Clash!"),
    ("27-1", "Moment of Fate"),
    ("27-2", "Moment of Fate"),
    ("28", "Twisted Tower"),
    ("endgame", "Repatriation"),
)

_STORY_CHAPTERS = tuple(
    Chapter(f"story:{number}", number, name, "story")
    for number, name in _STORY_MAPS
)

# The two mercenaries return briefly in chapter 7, then rejoin separately.
_SHINON_ABSENT = {"6", "8", "9", "10", "11", "12", "13", "14", "15", "16",
                  "17-1", "17-2", "17-3", "17-4", "18"}
_GATRIE_ABSENT = {"6", "8", "9", "10", "11", "12"}


def _availability(chapter):
    if chapter.number == "27-2":
        return ("ike", "mist")
    absent = set()
    if chapter.number in ("3", "4"):
        absent.update(("oscar", "boyd"))
    if chapter.number == "3":
        absent.add("rhys")
    if chapter.number in _SHINON_ABSENT:
        absent.add("shinon")
    if chapter.number in _GATRIE_ABSENT:
        absent.add("gatrie")
    if chapter.number == "15":
        absent.update(("muarim", "tormod"))
    if chapter.number == "28":
        absent.add("elincia")
    return tuple(character_id for character_id in recruited_by(
        CHARACTERS, _STORY_CHAPTERS, chapter
    ) if character_id not in absent)


_TRIAL_MAPS = (
    ("1", "Hillside Battle", "easy", (), "Complete the story once"),
    ("2", "Lonely Isle", "normal", (), "Clear Normal or Hard difficulty"),
    ("3", "Strange Turn", "hard", (), "Clear Hard difficulty"),
    ("4", "Desperation", "easy", ("fe7", "fe8"), "Link either GBA game"),
    ("5", "Escape", "easy", ("fe7",), "Link The Blazing Blade"),
    ("6", "Trapped", "easy", ("fe8",), "Link The Sacred Stones"),
)

CHAPTERS = tuple(
    replace(chapter, available_character_ids=_availability(chapter))
    for chapter in _STORY_CHAPTERS
) + tuple(
    Chapter(
        f"trial:{number}", number, name, POSTLUDE_CAMPAIGN,
        optional=True, requirement=requirement,
        available_character_ids=tuple(character.id for character in CHARACTERS),
        minimum_clear_difficulty=difficulty, linked_game_ids=links,
    )
    for number, name, difficulty, links, requirement in _TRIAL_MAPS
)
