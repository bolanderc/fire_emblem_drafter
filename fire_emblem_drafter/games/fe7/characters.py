"""Recruitable FE7 characters and their campaign-specific join chapters."""

from ...models import Character
from .supports import SUPPORT_PAIRS

# The chapter references are campaign-qualified; alternate maps use their
# boss name rather than the inconsistent A/B notation in chapter guides.
_ROSTER = (
    ("Lyn", "wind", "lyn:p eliwood:15 hector:16"),
    ("Sain", "wind", "lyn:1 eliwood:15 hector:16"),
    ("Kent", "anima", "lyn:1 eliwood:15 hector:16"),
    ("Florina", "light", "lyn:3 eliwood:15 hector:16"),
    ("Wil", "wind", "lyn:3 eliwood:15 hector:16"),
    ("Dorcas", "fire", "lyn:4 eliwood:11 hector:12"),
    ("Serra", "thunder", "lyn:5 eliwood:13 hector:12"),
    ("Erk", "thunder", "lyn:5 eliwood:14 hector:14"),
    ("Rath", "dark", "lyn:6 eliwood:21 hector:22"),
    ("Matthew", "wind", "lyn:6 eliwood:13 hector:11"),
    ("Nils", "ice", "lyn:7 eliwood:28 hector:30"),
    ("Lucius", "light", "lyn:7 eliwood:16 hector:17"),
    ("Wallace", "thunder", "lyn:9 eliwood:23:lloyd hector:24:lloyd"),
    ("Eliwood", "anima", "eliwood:11 hector:12"),
    ("Marcus", "ice", "eliwood:11 hector:12"),
    ("Lowen", "fire", "eliwood:11 hector:12"),
    ("Rebecca", "fire", "eliwood:11 hector:12"),
    ("Bartre", "thunder", "eliwood:11 hector:12"),
    ("Hector", "thunder", "eliwood:12 hector:11"),
    ("Oswin", "anima", "eliwood:12 hector:12"),
    ("Guy", "fire", "eliwood:13 hector:13"),
    ("Merlinus", "dark", "eliwood:14 eliwood:16 hector:14 hector:17"),
    ("Priscilla", "wind", "eliwood:14 eliwood:15 hector:14 hector:15"),
    ("Raven", "ice", "eliwood:16 hector:17"),
    ("Canas", "anima", "eliwood:16x hector:17x"),
    ("Dart", "fire", "eliwood:18 hector:19"),
    ("Fiora", "wind", "eliwood:18 hector:19"),
    ("Legault", "ice", "eliwood:19 hector:20"),
    ("Ninian", "ice", "eliwood:20 hector:21"),
    ("Isadora", "dark", "eliwood:21 hector:22"),
    ("Heath", "thunder", "eliwood:21 hector:22"),
    ("Hawkeye", "wind", "eliwood:22 hector:23"),
    ("Geitz", "thunder", "eliwood:23:linus hector:24:linus"),
    ("Farina", "anima", "hector:25"),
    ("Pent", "ice", "eliwood:24 hector:26"),
    ("Louise", "light", "eliwood:24 hector:26"),
    ("Karel", "light", "eliwood:25:kenneth eliwood:25:jerme hector:27:kenneth hector:27:jerme"),
    ("Harken", "fire", "eliwood:25:kenneth eliwood:25:jerme hector:27:kenneth hector:27:jerme"),
    ("Nino", "fire", "eliwood:26 hector:28"),
    ("Jaffar", "ice", "eliwood:26x eliwood:27 hector:28x hector:29"),
    ("Vaida", "fire", "eliwood:27 hector:29"),
    ("Karla", "dark", "hector:31x"),
    ("Renault", "anima", "eliwood:30 hector:32"),
    ("Athos", "anima", "eliwood:f1 hector:f1"),
)


def _make_character(name: str, affinity: str, recruitment: str) -> Character:
    character_id = name.lower()
    partners = tuple(
        second if first == character_id else first
        for first, second in SUPPORT_PAIRS
        if character_id in (first, second)
    )
    return Character(
        id=character_id,
        name=name,
        affinity=affinity,
        recruitment_chapter_ids=tuple(recruitment.split()),
        support_partner_ids=partners,
        is_lord=character_id in ("lyn", "eliwood", "hector"),
        free=character_id == "merlinus",
        draft_slot_id="ninian-nils" if character_id in ("ninian", "nils") else "",
    )


CHARACTERS = tuple(_make_character(*record) for record in _ROSTER)
