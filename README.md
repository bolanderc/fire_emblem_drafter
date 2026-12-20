# Fire Emblem Drafter

A Python library for generating legal Fire Emblem teams, finding compatible support pairings, and reporting required routes. Version 0.1.0 supports Fire Emblem: The Blazing Blade (FE7).

## Installation

Requires Python 3.8 or later. Clone the repository and run:

```sh
python -m pip install .
```

## Generate a draft

```python
from fire_emblem_drafter import FE7, DraftOptions, draft

result = draft(FE7, DraftOptions(
    campaign="hector",
    team_size=12,
    include_lyn=True,
    require_lords=True,
    lords_count_toward_size=False,
    seed=42,
))

print("Drafted:", [entry.name for entry in result.drafted])
print("Free units:", [entry.name for entry in result.free])

for support in result.supports:
    print(support.character_ids, support.affinities, support.bonus("A"))

for route in result.routes:
    print(route.name, [choice.name for choice in route.compatible_choices])
    if route.required:
        print(route.compatible_choices[0].requirement)

for chapter in result.required_chapters:
    print(chapter.name, chapter.requirement)
```

The same seed and options reproduce a draft. A missing seed produces a new random draft. `team_size` is the number of counted draft slots. When required lords are free, they appear in addition to that number.

### Options

| Option | Behavior |
| --- | --- |
| `campaign` | `lyn`, `eliwood`, or `hector` |
| `team_size` | Number of counted draft slots |
| `include_lyn` | Include Lyn's story before a main campaign |
| `require_lords` | Include all lords eligible for the campaign |
| `lords_count_toward_size` | Count required lords toward team size (default `True`) or make them free |
| `required_characters` / `excluded_characters` | Tuples of character IDs, such as `("lyn", "karel")`; a linked character ID applies to the shared slot |
| `route_choices` | Optional mapping from a route ID to one of its choices |
| `seed` | Optional integer for reproducible results |

FE7 main campaign route IDs and choices:

| Route | Choices |
| --- | --- |
| `four-fanged-offense` | `linus`, `lloyd` |
| `pale-flower-of-darkness` | `kenneth`, `jerme` |
| `pale-flower-recruit` | `karel`, `harken` |

For example, `route_choices={"four-fanged-offense": "lloyd"}` restricts the draft to Wallace's route. When a route is unconstrained, the result shows every compatible choice. Impossible combinations raise `ValueError`.

Wallace and Geitz are mutually exclusive, even with Lyn's story included. Karel and Harken are also exclusive. Farina and Karla are limited to Hector's campaign. Ninian and Nils occupy one slot together. Merlinus is a free unit in main campaigns and never counts toward team size.

The support pool contains all compatible pairs among selected units, including required free lords. As an automatically free unit, Merlinus is outside this pool. Nils has no support partners of his own, and supports are unavailable in standalone Lyn mode. Each pair has C, B and A bonus values, expressed as the in-game integer effect of that pair in isolation. The pool identifies possibilities and does not assign simultaneous support ranks or simulate experience, recruitment actions, or combat.

## Project structure

- `fire_emblem_drafter/models/` contains the shared character, chapter, game, support and route objects.
- `fire_emblem_drafter/games/fe7/` contains FE7-specific data and mechanics.
- `fire_emblem_drafter/drafting/` contains draft options, results and the shared engine.
- `legacy/fireemblemrandomizer.py` preserves the original script and its existing data for future game implementations.

Run the tests locally with:

```sh
python -m unittest discover -s tests -v
```

See [CHANGELOG.md](CHANGELOG.md) for release history.

## FE7 sources

- [Serenes Forest — Recruitment](https://serenesforest.net/blazing-sword/characters/recruitment/)
- [Serenes Forest — Support compatibility](https://serenesforest.net/blazing-sword/characters/supports/)
- [Serenes Forest — Support bonus calculation](https://serenesforest.net/blazing-sword/characters/supports/calculation/)
- [Serenes Forest — Gaiden and route requirements](https://serenesforest.net/blazing-sword/miscellaneous/gaiden-chapters/)
- [Triangle Attack — Chapter reference](https://fe7.triangleattack.com/chapters)
- [Fire Emblem Wiki — Affinities](https://fireemblemwiki.org/wiki/Affinity)
- [Fire Emblem Wiki — Alternate routes](https://fireemblemwiki.org/wiki/Alternate_route)
