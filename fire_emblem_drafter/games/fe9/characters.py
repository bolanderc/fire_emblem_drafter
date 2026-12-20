from ...models import Character
from .supports import SUPPORT_PAIRS


# Recruitment opportunities, including characters who leave and return.
_STORY_ROSTER = (
    ("Ike", "earth", ("story:p",)),
    ("Titania", "light", ("story:1",)),
    ("Oscar", "earth", ("story:1",)),
    ("Boyd", "fire", ("story:1",)),
    ("Rhys", "fire", ("story:2",)),
    ("Shinon", "thunder", ("story:3", "story:19",)),
    ("Gatrie", "light", ("story:3", "story:13",)),
    ("Soren", "dark", ("story:4",)),
    ("Mia", "fire", ("story:7",)),
    ("Ilyana", "light", ("story:8",)),
    ("Mist", "water", ("story:9",)),
    ("Rolf", "wind", ("story:9",)),
    ("Marcia", "fire", ("story:9",)),
    ("Lethe", "heaven", ("story:10",)),
    ("Mordecai", "water", ("story:10",)),
    ("Volke", "wind", ("story:10",)),
    ("Kieran", "wind", ("story:11",)),
    ("Brom", "water", ("story:11",)),
    ("Nephenee", "wind", ("story:11",)),
    ("Zihark", "earth", ("story:11",)),
    ("Sothe", "wind", ("story:12",)),
    ("Jill", "thunder", ("story:12",)),
    ("Astrid", "wind", ("story:13",)),
    ("Makalov", "thunder", ("story:14",)),
    ("Tormod", "fire", ("story:15",)),
    ("Muarim", "thunder", ("story:15",)),
    ("Stefan", "heaven", ("story:15",)),
    ("Devdan", "fire", ("story:16",)),
    ("Tanith", "earth", ("story:18",)),
    ("Reyson", "fire", ("story:18",)),
    ("Janaff", "thunder", ("story:18",)),
    ("Ulki", "water", ("story:18",)),
    ("Calill", "dark", ("story:20",)),
    ("Tauroneo", "thunder", ("story:21",)),
    ("Haar", "wind", ("story:23",)),
    ("Ranulf", "wind", ("story:23",)),
    ("Bastian", "wind", ("story:24",)),
    ("Lucia", "earth", ("story:24",)),
    ("Geoffrey", "fire", ("story:25",)),
    ("Largo", "wind", ("story:25",)),
    ("Elincia", "heaven", ("story:26",)),
    ("Nasir", "light", ("story:28",)),
    ("Ena", "earth", ("story:28",)),
    ("Tibarn", "heaven", ("story:endgame",)),
    ("Naesala", "dark", ("story:endgame",)),
    ("Giffca", "dark", ("story:endgame",)),
)

_TRIAL_ROSTER = (
    ("Oliver", "fire", 3),
    ("Shiharam", "fire", 5),
    ("Petrine", "thunder", 7),
    ("Bryce", "earth", 10),
    ("Ashnard", "fire", 15),
)


def _build_characters():
    partners = {name.lower(): [] for name, _, _ in _STORY_ROSTER}
    for first, second, _ in SUPPORT_PAIRS:
        partners[first].append(second)
        partners[second].append(first)
    return tuple(
        Character(name.lower(), name, affinity, joins, tuple(partners[name.lower()]),
                  is_lord=name == "Ike")
        for name, affinity, joins in _STORY_ROSTER
    ) + tuple(
        Character(name.lower(), name, affinity, (),
                  postlude_unlock=f"Complete the story {clears} times",
                  postlude_minimum_clears=clears)
        for name, affinity, clears in _TRIAL_ROSTER
    )


CHARACTERS = _build_characters()
