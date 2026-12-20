"""The two story routes and repeatable Creature Campaign dungeon maps."""

from dataclasses import replace

from ...models import Chapter
from ..availability import recruited_by
from .characters import STORY_CHARACTERS

_COMMON_START = (
    ("p", "The Fall of Renais"),
    ("1", "Escape!"),
    ("2", "The Protected"),
    ("3", "The Bandits of Borgo"),
    ("4", "Ancient Horrors"),
    ("5", "The Empire's Reach"),
    ("5x", "Unbroken Heart"),
    ("6", "Victims of War"),
    ("7", "Waterside Renvall"),
    ("8", "It's a Trap!"),
)

_EIRIKA_ROUTE = (
    ("9", "Distant Blade"),
    ("10", "Revolt at Carcino"),
    ("11", "Creeping Darkness"),
    ("12", "Village of Silence"),
    ("13", "Hamill Canyon"),
    ("14", "Queen of White Dunes"),
)

_EPHRAIM_ROUTE = (
    ("9", "Fort Rigwald"),
    ("10", "Turning Traitor"),
    ("11", "Phantom Ship"),
    ("12", "Landing at Taizel"),
    ("13", "Fluorspar's Oath"),
    ("14", "Father and Son"),
)

_COMMON_END = (
    ("15", "Scorched Sand"),
    ("16", "Ruled by Madness"),
    ("17", "River of Regrets"),
    ("18", "Two Faces of Evil"),
    ("19", "Last Hope"),
    ("20", "Darkling Woods"),
    ("f1", "Sacred Stone (Part 1)"),
    ("f2", "Sacred Stone (Part 2)"),
)

_STORY_CHAPTERS = tuple(
    Chapter(f"{campaign}:{number}", number.upper(), name, campaign)
    for campaign, route in (("eirika", _EIRIKA_ROUTE), ("ephraim", _EPHRAIM_ROUTE))
    for number, name in _COMMON_START + route + _COMMON_END
)


def _with_availability(chapter: Chapter) -> Chapter:
    number = chapter.number.lower()
    if number == "5x":
        return replace(chapter, available_character_ids=("ephraim", "forde", "kyle"),
                       free_guest_character_ids=("orson",))
    unavailable = set()
    if number == "1":
        # They join after the map ends, too late to act on it.
        unavailable.update(("vanessa", "moulder"))
    if number in ("6", "7"):
        unavailable.update(("ephraim", "forde", "kyle"))
    if number in ("9", "10", "11", "12", "13", "14"):
        unavailable.add("ephraim" if chapter.campaign == "eirika" else "eirika")
    return replace(chapter, available_character_ids=tuple(
        character_id for character_id in recruited_by(STORY_CHARACTERS, _STORY_CHAPTERS, chapter)
        if character_id not in unavailable
    ))


STORY_CHAPTERS = tuple(_with_availability(chapter) for chapter in _STORY_CHAPTERS)

# On a fresh Creature Campaign save, only the permanent story units are
# immediately usable. Bonus units can join on later visits after their unlock.
POSTLUDE_CAMPAIGN = "creature-campaign"
POSTLUDE_CHAPTERS = tuple(
    Chapter(
        id=f"{POSTLUDE_CAMPAIGN}:{dungeon_id}:{floor}",
        number=str(floor),
        name=f"{dungeon_name} — Floor {floor}",
        campaign=POSTLUDE_CAMPAIGN,
        optional=True,
        available_character_ids=tuple(character.id for character in STORY_CHARACTERS),
    )
    for dungeon_id, dungeon_name, floors in (("tower", "Tower of Valni", 8), ("ruins", "Lagdou Ruins", 10))
    for floor in range(1, floors + 1)
)

CHAPTERS = STORY_CHAPTERS + POSTLUDE_CHAPTERS
