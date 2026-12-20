# Fire Emblem Drafter

A Python library for generating legal Fire Emblem teams, finding compatible support pairings, and reporting required routes and map coverage. Version 0.3.0 supports Fire Emblem: The Blazing Blade (FE7), Fire Emblem: The Sacred Stones (FE8), and Fire Emblem: Path of Radiance (FE9).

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

for coverage in result.chapter_coverage:
    print(coverage.chapter.name, coverage.usable_character_ids, coverage.covered)
```

The same seed and options reproduce a draft. A missing seed produces a new random draft. `team_size` is the number of counted draft slots. When required lords are free, they appear in addition to that number.

### Options

| Option | Behavior |
| --- | --- |
| `campaign` | FE7: `lyn`, `eliwood`, `hector`. FE8: `eirika`, `ephraim`, `creature-campaign`. FE9: `story`, `trial-maps` |
| `team_size` | Number of counted draft slots |
| `include_lyn` | Include Lyn's story before a main campaign |
| `include_postlude` | Include Creature Campaign after either FE8 story route or Trial Maps after FE9's story |
| `require_lords` | Include all lords eligible for the campaign |
| `lords_count_toward_size` | Count required lords toward team size (default `True`) or make them free |
| `require_chapter_coverage` | Require a usable drafted unit or required free lord on every reachable map (default `True`) |
| `required_characters` / `excluded_characters` | Tuples of character IDs, such as `("lyn", "karel")`; a linked character ID applies to the shared slot |
| `route_choices` | Optional mapping from a route ID to one of its choices |
| `seed` | Optional integer for reproducible results |
| `completed_story_clears` | FE9 Trial Maps: full story clears at postlude entry (default 1) |
| `difficulty` | FE9 Trial Maps: highest cleared difficulty, `easy`, `normal` (default), or `hard` |
| `linked_gba_games` | FE9 Trial Maps: tuple containing `fe7`, `fe8`, or both (default empty) |

### Chapter coverage

Map coverage is enabled by default for FE7, FE8 and FE9, including reachable optional gaidens and postgame maps. A recruited unit counts on the first map where they can act, and temporary departures are taken into account. The result lists compatible maps and the selected characters usable on each one. Automatically free units such as Merlinus and free guests such as Orson never satisfy coverage. Required free lords can satisfy it.

For example, excluding Hector from an FE7 Hector-mode draft requires Matthew to cover the opening map. With `require_chapter_coverage=False`, FE7 drafts may select teams that leave some maps uncovered, matching the original 0.1.0 drafting behavior. Uncovered maps remain visible in the result.

Coverage assumes successful recruitment and survival, and checks unit availability rather than simulating turns, combat, recruitment actions or story unlock conditions.

### The Blazing Blade

FE7 main campaign route IDs and choices:

| Route | Choices |
| --- | --- |
| `four-fanged-offense` | `linus`, `lloyd` |
| `pale-flower-of-darkness` | `kenneth`, `jerme` |
| `pale-flower-recruit` | `karel`, `harken` |

For example, `route_choices={"four-fanged-offense": "lloyd"}` restricts the draft to Wallace's route. When a route is unconstrained, the result shows every compatible choice. Impossible combinations raise `ValueError`.

Wallace and Geitz are mutually exclusive, even with Lyn's story included. Karel and Harken are also exclusive. Farina and Karla are limited to Hector's campaign. Ninian and Nils occupy one slot together. Merlinus is a free unit in main campaigns and never counts toward team size.

The support pool contains all compatible pairs among selected units, including required free lords. As an automatically free unit, Merlinus is outside this pool. Nils has no support partners of his own, and supports are unavailable in standalone Lyn mode. Each pair has C, B and A bonus values, expressed as the in-game integer effect of that pair in isolation. The pool identifies possibilities and does not assign simultaneous support ranks or simulate experience, recruitment actions, or combat.

### The Sacred Stones

Use `FE8` with `campaign="eirika"` or `campaign="ephraim"`. Both routes have the same 33 permanent recruits, but the engine accounts for their different join times. Chapter 5x requires Ephraim, Forde or Kyle from the selected team to cover the map. Orson is reported through `coverage.chapter.free_guest_character_ids` on that map. He is a free guest for the story and never occupies a story draft slot.

The optional Creature Campaign postlogue adds ten recruitable characters to a combined draft. You can also draft separately for the postgame using `campaign="creature-campaign"`.

```python
from fire_emblem_drafter import FE8, DraftOptions, draft

result = draft(FE8, DraftOptions(
    campaign="eirika",
    team_size=12,
    include_postlude=True,
    required_characters=("lyon",),
    seed=42,
))

for unlock in result.postlude_unlocks:
    print(unlock.character_id, unlock.requirement)
```

Postgame bonus characters start locked. The draft must contain an immediately usable story character or required free lord to begin unlocking them, even with the story coverage option disabled. The Tower of Valni and Lagdou Ruins floors are represented using the starting roster for coverage. Repeated runs and kills are unlock requirements reported for selected bonus characters. The engine leaves gold, levels, equipment, combat and skirmish management to the player. Bonus characters have no support partners and become usable after their unlock. Orson may be drafted for Creature Campaign without counting as drafted story coverage in Chapter 5x.

### Path of Radiance

Use `FE9` with `campaign="story"`. The roster contains 46 possible story recruits across 34 story maps, with a maximum of 43 recruits on a single route. Chapter 17's four parts and Chapter 27's two parts have individual coverage reports. Ike is required by default coverage because he is the sole playable unit in the prologue. Only Ike and Mist can cover the Black Knight encounter in Chapter 27-2.

| Route | Choices |
| --- | --- |
| `black-knight` | `ena`, `nasir` |
| `royal-laguz` | `tibarn`, `naesala`, `giffca` |

Each route permits one of its listed recruits. Royal laguz occupy regular draft slots. The same restrictions apply to the cleared story roster in Trial Maps.

FE9 has eight affinities and 68 possible ranked supports. Each pair's `chapter_requirements` lists the cumulative C, B and A deployment thresholds. Both characters must be deployed at a chapter's start to earn a point. Chapter 17 as a whole earns one point, with neither later reinforcements nor mid-chapter recruits earning points for that chapter. The bonus values reflect the Tellius affinity formula, and rank bonuses apply within three spaces. The five-rank limit per character is left to the player when choosing actual supports from the pool.

The `innate_supports` result lists compatible adjacent-unit effects separately. Critical bonuses are mutual; when `critical_immunity` is true, the first unit grants immunity to the second. Innate bonuses are independent of support ranks.

#### Trial Maps

Use `campaign="trial-maps"` for a standalone draft or `include_postlude=True` with the story. By default the draft assumes one completed Normal clear with no GBA links, unlocking Hillside Battle and Lonely Isle. Hard unlocks Strange Turn. The FE7 or FE8 link unlocks Desperation; FE7 also unlocks Escape and FE8 unlocks Trapped.

The five Trial Map bonus units become available according to the number of full story clears.

| Character | Clears |
| --- | --- |
| Oliver | 3 |
| Shiharam | 5 |
| Petrine | 7 |
| Bryce | 10 |
| Ashnard | 15 |

```python
from fire_emblem_drafter import FE9, DraftOptions, draft

result = draft(FE9, DraftOptions(
    campaign="story",
    team_size=12,
    include_postlude=True,
    completed_story_clears=5,
    difficulty="hard",
    linked_gba_games=("fe7", "fe8"),
    required_characters=("jill", "shiharam"),
    seed=42,
))

for support in result.supports:
    print(support.character_ids, support.chapter_requirements, support.bonus("A"))
for bond in result.innate_supports:
    print(bond.character_ids, bond.critical_bonus, bond.critical_immunity)
```

The clear count includes the story clear in a combined draft. Unlocked bonus units can cover Trial Maps immediately, including a standalone draft consisting only of unlocked bonus units. Their unlock requirements are reported in `postlude_unlocks`. Normal support pairs in Trial Maps represent supports carried over from the completed story; Trial Maps do not build new ranks. The engine assumes recruitment and survival on the chosen route and does not simulate actual save state, deployment, levels, or combat.

## Project structure

- `fire_emblem_drafter/models/` contains the shared character, chapter, game, support and route objects.
- `fire_emblem_drafter/games/fe7/` contains FE7-specific data and mechanics.
- `fire_emblem_drafter/games/fe8/` contains FE8 story and postlogue data.
- `fire_emblem_drafter/games/fe9/` contains FE9 story, Trial Maps and Tellius support mechanics.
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

## FE8 sources

- [Serenes Forest — Recruitment](https://serenesforest.net/the-sacred-stones/characters/recruitment/)
- [Serenes Forest — Support compatibility](https://serenesforest.net/the-sacred-stones/characters/supports/)
- [Serenes Forest — Support bonus calculation](https://serenesforest.net/the-sacred-stones/characters/supports/calculation/)
- [Triangle Attack — Chapter reference](https://fe8.triangleattack.com/chapters)
- [Fire Emblem Wiki — Creature Campaign](https://fireemblemwiki.org/wiki/Creature_Campaign)
- [Fire Emblem Wiki — Affinities](https://fireemblemwiki.org/wiki/Affinity)

## FE9 sources

- [Serenes Forest — Recruitment](https://serenesforest.net/path-of-radiance/characters/recruitment/)
- [Fire Emblem Wiki — Availability chart](https://fireemblemwiki.org/wiki/Availability_chart/Path_of_Radiance)
- [Fire Emblem Wiki — Chapter list](https://fireemblemwiki.org/wiki/List_of_chapters_in_Fire_Emblem:_Path_of_Radiance)
- [Serenes Forest — Support compatibility and thresholds](https://serenesforest.net/path-of-radiance/characters/supports/)
- [Fire Emblem Wiki — Affinity and innate bonuses](https://fireemblemwiki.org/wiki/Support_bonuses_in_Fire_Emblem:_Path_of_Radiance)
- [Serenes Forest — Trial Maps](https://serenesforest.net/path-of-radiance/miscellaneous/trial-maps/)
- [Fire Emblem Wiki — Affinities](https://fireemblemwiki.org/wiki/Affinity)
