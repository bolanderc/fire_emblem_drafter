"""FE7 support compatibility and affinity bonuses."""

from typing import Iterable, Tuple

from ...models import Character, Support
from ..gba_supports import AFFINITY_BONUSES, build_gba_supports, support_bonus

# Each compatible pairing is listed once. Source: Serenes Forest support table.
_PARTNERS = (
    ("eliwood", "hector lyn ninian marcus lowen harken fiora"),
    ("lowen", "marcus isadora harken rebecca"),
    ("marcus", "merlinus isadora harken"),
    ("rebecca", "wil sain dart louise raven nino"),
    ("dorcas", "bartre geitz oswin vaida farina"),
    ("bartre", "raven canas karla renault"),
    ("hector", "lyn oswin matthew florina serra farina"),
    ("oswin", "matthew serra priscilla"),
    ("serra", "matthew florina sain lucius erk"),
    ("matthew", "jaffar guy legault"),
    ("guy", "rath karel priscilla louise"),
    ("merlinus", "nino vaida"),
    ("erk", "louise nino pent priscilla"),
    ("priscilla", "raven lucius sain heath"),
    ("lyn", "florina rath kent wil wallace"),
    ("wil", "rath dart wallace raven"),
    ("kent", "sain fiora farina wallace heath"),
    ("sain", "fiora louise isadora"),
    ("florina", "farina fiora ninian nino"),
    ("raven", "lucius"),
    ("lucius", "renault karel"),
    ("canas", "pent nino renault vaida"),
    ("dart", "farina geitz karel"),
    ("fiora", "farina pent geitz"),
    ("legault", "nino isadora jaffar heath"),
    ("ninian", "hawkeye"),
    ("isadora", "harken geitz renault"),
    ("heath", "vaida louise"),
    ("hawkeye", "pent louise"),
    ("geitz", "karel"),
    ("wallace", "renault vaida"),
    ("farina", "karla"),
    ("pent", "louise"),
    ("karel", "karla"),
    ("harken", "vaida"),
    ("nino", "jaffar"),
    ("vaida", "karla"),
)

SUPPORT_PAIRS = tuple(
    (character, partner)
    for character, partners in _PARTNERS
    for partner in partners.split()
)

def build_supports(characters: Iterable[Character]) -> Tuple[Support, ...]:
    return build_gba_supports(characters, SUPPORT_PAIRS, (("pent", "louise"),))
