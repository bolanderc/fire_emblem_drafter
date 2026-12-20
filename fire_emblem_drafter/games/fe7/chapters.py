"""Chapters and optional branches in FE7's three campaigns."""

from dataclasses import replace

from ...models import Chapter
from ..availability import recruited_by
from .characters import CHARACTERS

_LYN_CHAPTERS = (
    ("p", "A Girl from the Plains"),
    ("1", "Footsteps of Fate"),
    ("2", "Sword of Spirits"),
    ("3", "Band of Mercenaries"),
    ("4", "In Occupation's Shadow"),
    ("5", "Beyond the Borders"),
    ("6", "Blood of Pride"),
    ("7", "Siblings Abroad"),
    ("7x", "The Black Shadow", "Finish Chapter 7 within 15 turns."),
    ("8", "Vortex of Strategy"),
    ("9", "A Grim Reunion"),
    ("10", "The Distant Plains"),
)

# Eliwood and Hector have different chapter numbers for their shared maps.
# A missing number means that a chapter exists only in the other campaign.
_MAIN_CHAPTERS = (
    ("11", None, "Taking Leave"),
    (None, "11", "Another Journey"),
    ("12", "12", "Birds of a Feather"),
    ("13", "13", "In Search of Truth"),
    ("13x", "13x", "The Peddler Merlinus", "Visit the northwest village in Chapter 13."),
    ("14", "14", "False Friends"),
    (None, "15", "Talons Alight"),
    ("15", "16", "Noble Lady of Caelin"),
    ("16", "17", "Whereabouts Unknown"),
    ("16x", "17x", "The Port of Badon", "Keep at least one Caelin soldier alive in the preceding chapter."),
    ("17", "18", "Pirate Ship"),
    ("18", "19", "The Dread Isle"),
    ("18x", "19x", "Imprisoner of Magic", "Finish The Dread Isle within 15 turns."),
    (None, "19xx", "A Glimpse in Time", "Train Nils to level 7 in Lyn's story and defeat Kishuna in Chapter 19x."),
    ("19", "20", "Dragon's Gate"),
    ("20", "21", "New Resolve"),
    ("21", "22", "Kinship's Bond"),
    ("22", "23", "Living Legend"),
    ("22x", "23x", "Genesis", "Recruit and keep Hawkeye alive and earn more than 700 EXP in Living Legend."),
    ("23:linus", "24:linus", "Four-Fanged Offense (Linus)"),
    ("23:lloyd", "24:lloyd", "Four-Fanged Offense (Lloyd)"),
    (None, "25", "Crazed Beast"),
    ("24", "26", "Unfulfilled Heart"),
    ("25:kenneth", "27:kenneth", "Pale Flower of Darkness (Kenneth)"),
    ("25:jerme", "27:jerme", "Pale Flower of Darkness (Jerme)"),
    ("26", "28", "Battle Before Dawn"),
    ("26x", "28x", "Night of Farewells", "Recruit Nino, have her speak to Jaffar, and keep Jaffar alive."),
    ("27", "29", "Cog of Destiny"),
    ("28", None, "Valorous Roland"),
    (None, "30", "The Berserker"),
    ("29", "31", "Sands of Time"),
    ("29x", "31x", "Battle Preparations"),
    ("30", "32", "Victory or Death"),
    (None, "32x", "The Value of Life", "Finish Chapter 32 within 20 turns."),
    ("f1", "f1", "Light (Part 1)"),
    ("f2", "f2", "Light (Part 2)"),
)


def _chapter(campaign: str, reference: str, name: str, requirement: str = "") -> Chapter:
    number, _, route = reference.partition(":")
    return Chapter(
        id=f"{campaign}:{reference}",
        number=number.upper() if number in ("p", "f1", "f2") else number,
        name=name,
        campaign=campaign,
        route_choice_id=route or None,
        optional=bool(requirement),
        requirement=requirement,
        requires_prelude=reference == "19xx",
    )


def _main_chapters(campaign: str):
    number_index = 0 if campaign == "eliwood" else 1
    return tuple(
        _chapter(campaign, row[number_index], *row[2:])
        for row in _MAIN_CHAPTERS
        if row[number_index] is not None
    )


_CHAPTERS = (
    tuple(_chapter("lyn", *row) for row in _LYN_CHAPTERS)
    + _main_chapters("eliwood")
    + _main_chapters("hector")
)


def _with_availability(chapter: Chapter) -> Chapter:
    unavailable = set()
    if chapter.campaign != "lyn":
        # Ninian leaves for good after Cog of Destiny; Nils replaces her but
        # cannot deploy for Sands of Time or Battle Preparations.
        if chapter.id in (
            "eliwood:28", "eliwood:29", "eliwood:29x", "eliwood:30", "eliwood:f1", "eliwood:f2",
            "hector:30", "hector:31", "hector:31x", "hector:32", "hector:32x", "hector:f1", "hector:f2",
        ):
            unavailable.add("ninian")
        if chapter.id in ("eliwood:29", "eliwood:29x", "hector:31", "hector:31x"):
            unavailable.add("nils")
        if chapter.id in (
            "eliwood:28", "hector:30", "eliwood:f1", "eliwood:f2", "hector:f1", "hector:f2", "hector:32x",
        ):
            unavailable.add("merlinus")
    return replace(chapter, available_character_ids=tuple(
        character_id for character_id in recruited_by(CHARACTERS, _CHAPTERS, chapter)
        if character_id not in unavailable
    ))


CHAPTERS = tuple(_with_availability(chapter) for chapter in _CHAPTERS)
