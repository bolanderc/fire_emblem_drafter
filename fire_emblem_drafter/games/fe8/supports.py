"""Sacred Stones support compatibility."""

from typing import Iterable, Tuple

from ...models import Character, Support
from ..gba_supports import build_gba_supports

# Each pair is listed once; the original roster was cross-checked with the
# Serenes Forest support table.
_PARTNERS = (
    ("eirika", "ephraim forde innes larachel saleh seth tana"),
    ("seth", "franz garcia natasha cormag"),
    ("franz", "amelia gilliam forde natasha"),
    ("gilliam", "garcia syrene moulder neimi"),
    ("vanessa", "moulder syrene lute forde innes"),
    ("moulder", "colm syrene"),
    ("ross", "garcia lute amelia ewan gerik"),
    ("garcia", "dozla neimi"),
    ("neimi", "colm amelia artur"),
    ("colm", "marisa rennac kyle"),
    ("artur", "lute tethys cormag joshua"),
    ("lute", "knoll kyle"),
    ("natasha", "joshua knoll cormag"),
    ("joshua", "innes larachel marisa gerik"),
    ("ephraim", "kyle forde myrrh larachel duessel tana"),
    ("forde", "kyle"),
    ("kyle", "syrene"),
    ("tana", "syrene cormag innes marisa"),
    ("amelia", "ewan duessel"),
    ("innes", "gerik larachel"),
    ("gerik", "tethys marisa saleh"),
    ("tethys", "ewan marisa rennac"),
    ("larachel", "dozla rennac"),
    ("dozla", "ewan myrrh rennac"),
    ("saleh", "myrrh ewan"),
    ("cormag", "duessel"),
    ("duessel", "knoll"),
)

SUPPORT_PAIRS = tuple(
    (character, partner)
    for character, partners in _PARTNERS
    for partner in partners.split()
)


def build_supports(characters: Iterable[Character]) -> Tuple[Support, ...]:
    return build_gba_supports(characters, SUPPORT_PAIRS)
