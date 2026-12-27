# Fire Emblem Drafter

A Python library for generating legal Fire Emblem teams, finding compatible support pairings, and reporting required routes and map coverage. Version 1.1.0 supports The Blazing Blade (FE7), The Sacred Stones (FE8), Path of Radiance (FE9), Radiant Dawn (FE10), Shadow Dragon (FE11), Awakening (FE13), Fates (FE14), Echoes: Shadows of Valentia (FE15), Three Houses (FE16), Engage (FE17), and Fortune’s Weave (FE18).

## Installation

Requires Python 3.8 or later. Clone the repository and run:

```sh
python -m pip install .
```

## Generate a draft

```python
from fire_emblem_drafter import FE7, FE7Options, draft

result = draft(FE7, FE7Options(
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

Each game has a frozen options dataclass inheriting `BaseDraftOptions`, which contains the shared campaign, team size, lord and retainer policies, support-partner rule, class randomization, character constraints, route choices, seed and coverage settings.

| Options type | Additional settings |
| --- | --- |
| `FE7Options` | `include_lyn` |
| `FE8Options` | `include_postlude`, `both_routes_cleared` |
| `FE9Options` | `include_postlude`, `completed_story_clears`, `difficulty`, `linked_gba_games` |
| `FE10Options` | `lord_scope`, `include_tower`, `tower_size`, `new_game_plus`, `transferred_a_supports` |
| `FE11Options` | `include_gaidens` |
| `FE13Options` | `include_children`, `avatar_gender`, `parent_draft_policy`, `required_marriages`, `include_spotpass_paralogues`, `include_dlc_classes` |
| `FE14Options` | `include_children`, `avatar_gender`, `avatar_talent`, `avatar_boon`, `avatar_bane`, `lord_scope`, `parent_draft_policy`, `required_marriages`, `required_friendships`, `include_partner_seals`, `include_friendship_seals`, `owned_campaign_count`, `include_dlc_classes`, `include_dlc_anna` |
| `FE18Options` | `require_auto_recruits`, `include_limited_classes`, `fresh_start`, `avatar_gender`, starting resources, completed routes and quests, prior rosters and drafts |
| `FE17Options` | `randomize_emblems`, `include_dlc_emblems`, `include_xenologue_recruits`, `include_xenologue_classes`, `xenologue_cleared_after_chapter` |
| `FE16Options` | `avatar_gender`, `randomize_dancer`, `dancer_character_id`, `include_ashen_wolves`, `include_dlc_anna`, `include_dlc_classes`, `cindered_shadows_cleared_chapters` |
| `FE15Options` | `alm_team_size`, `celica_team_size`, `include_postlude`, `thabes_size`, `pitchfork_count`, `allow_dread_fighter_loop`, `include_overclasses`, `include_dlc_supports` |

Import the matching options type from `fire_emblem_drafter` and pass it to `draft(game, options)`. Each typed constructor retains its game-specific settings, and shared capabilities are validated for the selected game, and `draft` validates that the options type matches the game. Use `BaseDraftOptions` directly for the game's defaults. Existing `DraftOptions` calls, including the original positional parameter order and `DraftOptions(**saved_options)`, remain supported. The entry point adapts them to the matching game-specific options.

| Option | Behavior |
| --- | --- |
| `campaign` | FE7: `lyn`, `eliwood`, `hector`. FE8: `eirika`, `ephraim`, `creature-campaign`. FE9: `story`, `trial-maps`. FE10: `story`. FE11: `normal`, `hard`. FE13: `story`. FE14: `birthright`, `conquest`, `revelation`. FE15: `story`, `act6`. FE16: `crimson-flower`, `silver-snow`, `azure-moon`, `verdant-wind`, `cindered-shadows`, `random`. FE17: `story`. FE18: `cai`, `dietrich`, `theodora`, `leda`, `salvation`. All games accept `random` |
| `campaign_pool` | Optional distinct campaign IDs for random selection. Defaults to main campaigns only |
| `team_size` | Number of counted draft slots |
| `include_lyn` | Include Lyn's story before a main campaign |
| `include_postlude` | Include Creature Campaign after FE8, Trial Maps after FE9, or Act 6 after FE15's story |
| `require_lords` | Include all lords eligible for the campaign |
| `lords_count_toward_size` | Count required lords toward team size (default `True`) or make them free |
| `require_retainers` | Include the campaign's designated core companions as counted slots (default `False`) |
| `require_recruit_supports` | Every optional recruit needs an attainable native support partner on the team (default `False`) |
| `require_chapter_coverage` | Enforce coverage according to the selected scope (default `True`) |
| `coverage_scope` | `required` (mandatory story and draft prerequisites, default), `story` (mandatory story), or `reachable` (all reachable finite maps in enabled content) |
| `required_characters` / `excluded_characters` | Tuples of character IDs, such as `("lyn", "karel")`; a linked character ID applies to the shared slot |
| `route_choices` | Optional mapping from a route ID to one of its choices |
| `seed` | Optional integer for reproducible results |
| `completed_story_clears` | FE9 Trial Maps: full story clears at postlude entry (default 1) |
| `difficulty` | FE9 Trial Maps: highest cleared difficulty, `easy`, `normal` (default), or `hard` |
| `linked_gba_games` | FE9 Trial Maps: tuple containing `fe7`, `fe8`, or both (default empty) |
| `lord_scope` | FE10: `commanders` (default) or `protagonists` for Ike and Micaiah |
| `include_tower` | FE10: generate a Tower subset, with maximum legal size by default |
| `tower_size` | FE10: optional exact initial Tower size (7–17); implies `include_tower` |
| `new_game_plus` | FE10: permit Pelleas and Lehran after loading Clear Data (default `False`) |
| `transferred_a_supports` | FE10: tuple of FE9 A-support character ID pairs (default empty) |
| `include_gaidens` | FE11: permit feasible gaiden recruits (default `False`) |
| `randomize_classes` | FE8: choose legal promotion paths. FE9: choose promotion weapon types. FE11: assign tier-legal reclasses. FE13 and FE14: choose legal base/special classes and promotions. FE15: choose development branches. FE16: select legal final classes and development paths. FE17: select legal final classes using assigned Emblems. FE18: select final classes and certification paths (default `False`) |
| `include_children` | FE13: permit optional child recruits; Lucina remains available (default `True`) |
| `avatar_gender` | FE13, FE14, FE16, FE18: `male`, `female`, or `random` (default). FE18 also accepts `m` and `f` |
| `parent_draft_policy` | FE13: `any` (default), `fixed`, or `both` |
| `required_marriages` | FE13: tuple of pairs of character IDs (default empty) |
| `include_spotpass_paralogues` | FE13: six additional native story characters (default `False`) |
| `include_dlc_classes` | FE13: permit Bride and Dread Fighter (default `False`) |
| `both_routes_cleared` | FE8: permit extra trainee branches after completing both Eirika's and Ephraim's routes (default `False`) |

### Common drafting contract

The default coverage scope requires mandatory story battles and optional battles necessary for the selected roster, route, class or assigned Emblem. The `story` scope removes optional prerequisite battles from the coverage requirement while keeping their unlock conditions. The `reachable` scope also checks enabled, legally reachable finite optional battles. An explicitly selected standalone postgame or trial mode checks its eligible battles. Disabling coverage preserves these reports and game-specific progression constraints.

Any selected unit counts from the first map on which they can act. Temporarily absent units, free utility units and guests normally do not count. Undrafted characters may perform required recruitment interactions without coverage credit. Army splits must have a jointly feasible allocation. `coverage_feasible` evaluates the scope even when enforcement is off. Each `chapter_coverage` row has `coverage_required`, `coverage_reason`, `usable_character_ids` and `scripted_free_character_ids`. A row can be covered by a designated scripted exemption without adding a draft slot. Optional reports identify reachable alternatives and do not require completion merely by appearing in the result.

Scripted free encounters are Lyn's prologue; Ike's prologue; Radiant Dawn 1-9 (Micaiah and the Black Knight); Shadow Dragon's Normal prologue; Awakening's opening tutorial; Fates' common opening Chapters 0–5; Echoes' childhood tutorial and Alm's three Act 5 solo fights; Three Houses' opening battle; and Alear's prologue. Noncombat battle preparations and fixed-army DLC battles are exempt. Exemptions only apply on those maps.

The lord policy distinguishes explicitly required lords from randomly selected ones. A lord explicitly required by the player or through `require_lords` is free when `lords_count_toward_size=False`. Existing optional Tower party counting rules continue to apply.

```python
from fire_emblem_drafter import FE10, FE10Options, draft

result = draft(FE10, FE10Options(
    "story", 15, excluded_characters=("micaiah",), seed=42,
))
encounter = next(row for row in result.chapter_coverage if row.chapter.number == "1-9")
assert encounter.scripted_free_character_ids == ("micaiah", "black-knight")
assert result.coverage_feasible
```

### Retainers

`require_retainers` forces a curated group of core companions associated with the campaign's protagonist or protagonists. These are counted slots. The selections are drafting conventions based on narrative relationships and core starting parties. Other automatically recruited units remain random candidates. FE7 with Lyn's prelude adds her two knights. Shadow Dragon Normal excludes mandatory casualties before forcing surviving retainers. Fortune's Weave retains its independent legacy `require_auto_recruits` option.

| Game | Campaign | Designated retainers |
| --- | --- | --- |
| FE7 | `lyn` | Kent, Sain |
| FE7 | `eliwood` | Marcus, Lowen |
| FE7 | `hector` | Oswin, Matthew, Serra |
| FE8 | `eirika` | Seth, Franz |
| FE8 | `ephraim` | Forde, Kyle |
| FE8 | `creature-campaign` | Seth, Forde, Kyle |
| FE9 | `story` | Titania, Soren, Oscar, Boyd |
| FE9 | `trial-maps` | Titania, Soren, Oscar, Boyd |
| FE10 | `story` | Sothe, Titania, Soren |
| FE11 | `normal` | Jagen, Cain, Abel, Gordin, Frey, Draug |
| FE11 | `hard` | Jagen, Cain, Abel, Gordin, Draug |
| FE13 | `story` | Frederick, Lissa |
| FE14 | `birthright` | Jakob, Felicia |
| FE14 | `conquest` | Jakob, Felicia |
| FE14 | `revelation` | Jakob, Felicia |
| FE15 | `story` | Lukas, Mae, Boey, Genny |
| FE15 | `act6` | Lukas, Mae, Boey, Genny |
| FE16 | `crimson-flower` | Hubert |
| FE16 | `silver-snow` | Flayn |
| FE16 | `azure-moon` | Dedue |
| FE16 | `verdant-wind` | Hilda |
| FE16 | `cindered-shadows` | Balthus, Constance, Hapi |
| FE17 | `story` | Vander, Clanne, Framme |
| FE18 | `cai` | Peter, Tialla |
| FE18 | `dietrich` | Fabio, Esmeralda |
| FE18 | `theodora` | Bonaventure, Tobias |
| FE18 | `leda` | Buccar, Mu, Sirocco |
| FE18 | `salvation` | Hong Hua, Troy |

### Support-partner rule

`require_recruit_supports=True` requires each optional recruit in the selected team to have a reachable native support partner within that team, including required free lords. Lords and mandatory automatic recruits can furnish partners and are exempt from needing one themselves. Optional retainers are subject to the same rule as other optional recruits. Fortune's Weave requires a conversation, and Shadow Dragon requires attainable support points. `eligible_support_partners` reports the qualifying pairs, while each game's native support result retains its own bonus and relationship details. Awakening and Fates validate that all required partners can exist under one compatible set of marriages, including when the player calls the relationship validator.

The shared roster search considers additional partner selections and alternate rosters when an initial draw cannot meet the constraints. The bounded search raises `DraftSearchExhausted` (a `ValueError` subclass) when it reaches its limit without establishing feasibility. FE18 resource scheduling continues to report conditional estimates where exact in-game schedules remain unverified.

```python
from fire_emblem_drafter import FE18, FE18Options, draft

result = draft(FE18, FE18Options(
    "random", 8, campaign_pool=("cai", "leda"),
    require_retainers=True, require_recruit_supports=True, seed=42,
))
```

Recruitment and companion references include [The Blazing Blade character profiles](https://www.nintendo.com/jp/fe/en/characters/series/07.html), the Serenes Forest recruitment guides for [FE7](https://serenesforest.net/blazing-sword/characters/recruitment/), [FE8](https://serenesforest.net/the-sacred-stones/characters/recruitment/), [FE9](https://serenesforest.net/path-of-radiance/characters/recruitment/), [FE10](https://serenesforest.net/radiant-dawn/characters/recruitment/), [FE11](https://serenesforest.net/shadow-dragon/characters/recruitment/), [FE13](https://serenesforest.net/awakening/characters/recruitment/main-story/), [FE14](https://serenesforest.net/fire-emblem-fates/revelation/character-recruitment/), [FE15](https://serenesforest.net/fire-emblem-echoes-shadows-valentia/characters/recruitment/), [FE16](https://serenesforest.net/three-houses/characters/recruitment/), [FE17](https://serenesforest.net/engage/characters/recruitment/) and [Anna's Notebook](https://annasnotebook.net/en/) for FE18.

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
from fire_emblem_drafter import FE8, FE8Options, draft

result = draft(FE8, FE8Options(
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

#### Class promotions

Every FE8 draft includes the canon recruitment class of each selected character and any fixed promotion. Set `randomize_classes=True` to choose a legal promotion for classes with multiple options. Ross, Amelia and Ewan receive a two-stage path reported in `intermediate_class_ids` and `promotion_class_id`. Fixed promotions, prepromotes and special classes retain their normal behavior. Players who have cleared both story routes can set `both_routes_cleared=True` to include the extra trainee paths, including in Creature Campaign.

```python
from fire_emblem_drafter import FE8, FE8Options, draft

result = draft(FE8, FE8Options(
    "eirika", 12, required_characters=("ross", "amelia", "ewan"),
    randomize_classes=True, both_routes_cleared=True, seed=42,
))
for assignment in result.class_assignments:
    print(assignment.character_id, assignment.assigned_class_id,
          assignment.intermediate_class_ids, assignment.promotion_class_id)
```

With randomization off, branching promotions remain unselected. Promotions are planned choices and assume the player can obtain the relevant items and meet the promotion conditions.

### Path of Radiance

Use `FE9` with `campaign="story"`. The roster contains 46 possible story recruits across 34 story maps, with a maximum of 43 recruits on a single route. Chapter 17's four parts and Chapter 27's two parts have individual coverage reports. Ike can be used for free in the prologue. Only Ike and Mist can cover the Black Knight encounter in Chapter 27-2.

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
from fire_emblem_drafter import FE9, FE9Options, draft

result = draft(FE9, FE9Options(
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

#### Class promotions

FE9 drafts include canon recruitment classes and fixed promotions, including Volke's Assassin promotion. Sothe and laguz have no promotion. With `randomize_classes=True`, Oscar, Kieran, Astrid and Makalov receive one additional legal weapon type when promoting to Paladin, excluding their starting weapon. Soren, Ilyana and Tormod receive a choice of staff or knife when promoting to Sage. These choices appear in `promotion_weapon_type`. Already promoted characters retain their recruitment classes and existing weapon access. With randomization off, these optional weapon choices remain unselected. The class assignments for Trial Maps describe the same recruitment and promotion paths available in story play.

### Radiant Dawn

Use `FE10` with `campaign="story"`. There are 73 playable character records across 43 maps, including the Black Knight as a temporary free guest. The default draft pool has 70 regular characters; New Game+ adds Pelleas and Lehran. Micaiah and the Black Knight are free combatants in Chapter 1-9.

The `commanders` lord policy includes Micaiah, Ike, Elincia, Nephenee, Lucia, Geoffrey and Tibarn. The `protagonists` policy includes Micaiah and Ike. Both use the shared `require_lords` and counted/free options.

Jill and Zihark can independently stay with Micaiah or join Ike during Part III. The engine checks the restrictions against the selected team's map coverage.

| Route | Choices |
| --- | --- |
| `jill-defection` | `jill-stay`, `jill-early` (3-7), `jill-late` (3-E) |
| `zihark-defection` | `zihark-stay`, `zihark-early` (3-7), `zihark-late` (3-E) |

Units who defect early can act with Micaiah in 3-6 and then with Ike from 3-7. Units who defect in 3-E remain available to Micaiah in 3-12 and 3-13. Defection assumes successful recruitment, including use of the normal recruiters or the relevant transferred support.

#### Part IV army coverage

One campaign-wide draft is checked for a feasible split into the Silver (4-P, 4-3), Greil (4-1, 4-4), and Hawk (4-2, 4-5) armies. Forced assignments reserve army capacity even for undrafted characters. Flexible recruits may be assigned to any one army. Late arrivals are restricted to their actual maps and cannot cover an earlier map of that army.

The bounded search uses distinct-unit matching constraints for the three armies. A single flexible unit cannot satisfy two uncovered armies at once. `chapter_coverage` lists selected units usable on a given map across compatible allocations, and `coverage_feasible` indicates whether the entire campaign can be covered simultaneously. With coverage disabled, it can be false even when some individually possible map coverages overlap. The player can choose any feasible assignment.

#### Tower of Guidance

```python
from fire_emblem_drafter import FE10, FE10Options, draft

result = draft(FE10, FE10Options(
    campaign="story",
    team_size=20,
    include_tower=True,
    tower_size=12,
    new_game_plus=True,
    required_characters=("pelleas", "nasir"),
    route_choices={"jill-defection": "jill-stay"},
    transferred_a_supports=(("oscar", "tanith"),),
    seed=42,
))

print(result.tower.initial_character_ids)
print(result.tower.late_character_ids)
print(result.coverage_feasible)
```

The optional Tower subset requires Ike, Micaiah, Sothe, Sanaki, Ena, Kurthnaga and at least one heron in the campaign draft. These mandatory units and the chosen heron follow the counted/free lord policy, even if the general lord requirement is off. The initial Tower selection contains all six mandatory characters, one heron and up to ten other drafted units. Other herons can still be drafted for the earlier campaign. Specify `tower_size` to select an exact number of initial usable drafted or required-free units, counting the mandatory characters and heron. Omit the size to select as many as legally fit.

Nasir and Gareth may be recruited in 4-E-4, and Lehran in 4-E-5. Each is a normal counted draft candidate and is included in `late_character_ids` when selected. They occupy no initial Tower slots. The Tower coverage report respects the chosen subset and late arrivals. Without the optional selection, coverage checks the possibility of deploying a usable drafted character in each Tower map.

Pelleas requires sparing him in 3-13 on a New Game+ playthrough. Lehran requires the Black Knight's deployment in 1-E and his surviving a fight with Ike in 3-7, triggering Ike's memory scene in 4-E-2. These requirements are exposed through each character's `recruitment_requirement`.

#### Buddy and bond supports

FE10 uses eight affinities with stronger Heaven and Earth bonuses and rounds half-points up after combining and scaling the affinities. Any compatible pair can establish one buddy relationship, and each character can have only one buddy at a time. The draft lists possible pairings that can share a map under compatible routes, army assignments and the Tower subset when requested. Lehran and the Black Knight cannot establish buddy supports. Micaiah and Sothe start at A.

The 43 default playable-character bond pairs provide equal critical and critical avoidance bonuses when adjacent. Extra bonds can be supplied through valid disjoint FE9 A-support pairs; transfers add a +5 bond where no default bond exists. A valid FE9 pair with an unavailable FE10 counterpart has no effect. The result lists usable bonds in `innate_supports`, with `critical_bonus` and `critical_avoid_bonus`. The pool identifies possible relationships without assigning actual buddy ranks, simulating support points, or enforcing combat and recruitment actions.

### Shadow Dragon

Use `FE11` with `campaign="normal"` or `campaign="hard"`. The 59 named characters and 34 possible maps include Normal's four prologue maps and five optional gaidens. All five Hard difficulties share the same recruitment and chapter structure. Marth is the lord and can be counted or free using the common lord options.

```python
from fire_emblem_drafter import FE11, FE11Options, draft

result = draft(FE11, FE11Options(
    campaign="normal",
    team_size=12,
    include_gaidens=True,
    randomize_classes=True,
    seed=42,
))

for assignment in result.class_assignments:
    print(assignment.character_id, assignment.assigned_class_id,
          assignment.promotion_class_id, assignment.earliest_reclass_chapter_id)

print(result.prologue_casualties)
```

Normal requires an undrafted prologue companion as the decoy. Drafting Norne requires an additional undrafted companion to be lost. Both decisions are returned in `prologue_casualties`; Hard skips the prologue and excludes Frey and Norne.

The `arran-samson` route accepts `arran` or `samson`, and the `finale` route accepts `gotoh` or `nagi`. Nagi is also mutually exclusive with Tiki. Gaiden recruitment requires `include_gaidens=True`. Chapters 6x, 12x, 17x and 20x require at most 15 surviving units at the preceding checkpoint, including Marth and any undrafted units needed for subsequent drafted recruits. The engine assumes other undrafted units can be lost as necessary. Chapter 24x requires the Nagi route and forfeiting Tiki and Falchion. `required_chapters` identifies gaidens needed by the selected roster or requested route, while `chapter_coverage` includes feasible reachable maps.

#### Classes

Each character has a class profile and a canon recruitment class. The shared class catalog identifies reclass families, recruitment tiers, legal reclass sets and offline promotions. Default drafts return the canon classes. Randomized drafts preserve the character's recruitment tier and legal reclass set, leave unique classes fixed, and use normal offline promotions (including Pegasus Knight to Dracoknight). Reclassing starts at Chapter 4. The matching algorithm assigns a distinct family-capacity slot to each reclassable unit when its first preparation becomes available, assuming other units can be managed to accommodate the assignments. If an optional map is skipped, the assignment can be made at the next preparation. The same seed and roster options select the same characters with either class mode.

#### Supports

FE11's 126 directional relationships report the receiving character first and the supporting character second in `character_ids`. Each returned support includes starting points, cumulative C/B/A chapter thresholds, rank bonuses and `maximum_rank`, which is the highest theoretically attainable rank across compatible maps. Actual support points depend on which characters the player deploys together.

### Awakening

Use `FE13` and `FE13Options` with `campaign="story"`. The base pool comprises 43 native characters, including Lucina and the 12 optional child recruits. Enable `include_spotpass_paralogues` to permit Gangrel, Walhart, Emmeryn, Yen'fay, Aversa and Priam after Chapter 25. Legacy guest characters are outside the draft pool. The SpotPass option assumes access to previously obtained content; official SpotPass distribution ended in April 2024.

Chrom and Robin are the required lords. The Premonition and prologue permit Chrom and Robin as scripted free combatants. The chapter catalog includes all 28 main maps and 23 paralogues, plus the two optional DLC class-item maps. The result reports feasible reachable paralogues, considering marriages and world-map access. Optional recruitment can be delayed; coverage uses feasible earliest recruitment schedules. Recruits who can act during their recruitment map count toward coverage. The optional DLC maps are required only when a selected class requires their items.

#### Marriages and children

```python
from fire_emblem_drafter import FE13, FE13Options, draft, validate_awakening_marriages

result = draft(FE13, FE13Options(
    "story", 7,
    required_characters=("lucina", "cynthia", "severa"),
    parent_draft_policy="both",
    required_marriages=(("chrom", "sumia"), ("cordelia", "gregor")),
    seed=42,
))

for child in result.awakening.parent_choices:
    print(child.character_id, [choice.parent_ids for choice in child.choices])

assert validate_awakening_marriages(result, (("chrom", "sumia"), ("cordelia", "gregor")))
```

With `parent_draft_policy="any"`, undrafted characters may be recruited for marriages. `fixed` requires the child's fixed parent; `both` requires both playable parents. A required free lord counts as drafted for these policies. Use `include_children=False` to exclude optional children from the draft pool while retaining Lucina. Undrafted characters can still fulfill recruitment prerequisites. Chrom must marry by the end of Chapter 11; `village-maiden` is a special non-draftable spouse ID. For Olivia's forced marriage, gain at least two support points with Chrom in Chapter 11 and avoid a C support with another candidate.

The solver reports independently extendable parent choices and possible Chrom spouses in `result.awakening`. Players choose the actual marriages. Use `validate_awakening_marriages(result, marriages)` to check a completed plan or pass `complete=False` to check a partial plan. The validator incorporates marriages already required by the draft and returns a `MarriageValidation` with `valid` and `reason` fields. Support grinding is assumed available.

#### Classes and supports

`randomize_classes=True` selects a base or special class and legal promotion for each drafted unit. Each child's class must be supported by a jointly feasible marriage plan. Its `ParentChoice` entries expose the compatible parent pairs, recruitment class, available class IDs and any optional parent recruitment maps. Morgan's recruitment class can depend on the other parent; if multiple classes remain possible, the canon class is reported in the parent choices. Third-generation Morgan also reports compatible grandparent marriages when the other parent is a child. The `include_dlc_classes` option also allows male Dread Fighters and female Brides. Assigned DLC classes require Lost Bloodlines 2 or Smash Brethren 2, respectively. These options assume the DLC episodes are available.

FE13 support records include cumulative support point thresholds and C/B/A/S Dual Support bonuses. S support is available only when that marriage extends to a globally legal plan. `family_conditions` describes alternative parent/sibling marriage conditions, which start at C. Nonempty conditions contain marriage pairs that must hold together. Ordinary and family versions are distinguished by `ordinary_support` and `family_point_requirements`. Use `dual_support_bonus(("S", "A"))` to calculate the combined bonus from allied support levels, and `pair_up_bonus("grandmaster", "A", (25, 31, 27, 32, 33, 10, 12))` for the class, support and optional raw-stat Pair Up contribution. The result also includes the relevant class bonus vectors. The engine assumes successful recruitment, survival, training and access to the stated content. Combat and inherited skill choices are left to the player.

## Fates (FE14)

Use `FE14Options` with `campaign="birthright"`, `"conquest"` or `"revelation"`. Each route includes the opening six maps, the route-specific story and reachable paralogues and Castle Invasions. Optional DLC Anna is enabled separately from DLC classes; captured enemies and legacy guests are outside the draft pool.

```python
from fire_emblem_drafter import FE14, FE14Options, draft, validate_fates_relationships

result = draft(FE14, FE14Options(
    "revelation", 20,
    require_lords=True,
    avatar_gender="female",
    avatar_talent="samurai",
    avatar_boon="speed",
    avatar_bane="random",
    parent_draft_policy="both",
    randomize_classes=True,
    include_partner_seals=True,
    include_friendship_seals=True,
    owned_campaign_count=3,
    seed=42,
))
assert validate_fates_relationships(result, complete=False)
```

The default `lord_scope="corrin"` requires Corrin when `require_lords=True`. Use `"protagonists"` for Corrin and Azura, or `"royals"` for both and every permanent royal sibling available on the route. The common opening Chapters 0–5 permit Corrin as a scripted free combatant. Felicia and Jakob have gender-dependent availability. Revelation Scarlet is a temporary guest, while Gunter remains eligible until his departure. Conquest Chapter 15 restricts deployment to Corrin, Azura and Gunter. Conquest's `route_choices={"shura": "spare"}` or `"kill"` constrains the recruitment decision. Birthright reports the A-rank Corrin/Kaze deadline when necessary for the draft.

Children are optional draft candidates. The `any`, `fixed` and `both` parent policies have the same meaning as in Awakening. The family solver enforces route eligibility, one spouse per character, the special same-sex S supports, sibling restrictions, and legal recruitment prerequisites. A player's chosen relationships can be supplied through `required_marriages` and directional `required_friendships`. These are pairs of character IDs, with the Friendship Seal user first.

`result.fates.parent_choices` lists globally extendable parent alternatives. `class_requirements` reports the alternative marriage and friendship conditions for each randomized class. `validate_fates_relationships(result, marriages, friendships)` checks a complete plan, including relationships initially required by the options. Use `complete=False` to check whether a partial plan can be extended.

By default, classes remain canon and Corrin's talent is chosen using the seed. A specific talent can be supplied using its base-family ID, such as `"samurai"`. With `randomize_classes=True`, innate and inherited class families are randomized with legal route-specific promotion branches. Promoted recruits receive promoted options, and gender-specific class variants are enforced. Partner and Friendship Seal options allow class borrowing only from drafted characters or required free lords. Owned-campaign bonuses grant up to two Dread Fighters with two owned campaigns and two additional Dark Falcons with three. With DLC classes enabled, repeatable class items and the limited Lodestar and Great Lord items are tracked independently of ownership bonuses. The required DLC maps are reported as unlocks; separate-army DLC maps do not need drafted-unit coverage.

Support records are directional (receiver first). Each gives possible C/B/A/S ranks, eligible A+ or Corrin A-rank friendships, cumulative point thresholds, conditional family relationships and parent-dependent bonus choices. Use `support.bonus("A", choice_index=0)` for Attack Stance or `support.guard_bonus("sky-knight", "A", choice_index=0)` for the class and support contributions to Guard Stance. The Guard Stance combat dodge bonus is a standard +5.

Corrin's boon and bane are independently configurable with `avatar_boon` and `avatar_bane`. Both default to `"random"` and are selected reproducibly from the 56 legal distinct-stat combinations using the draft seed. Choose one or both explicitly from `hp`, `strength`, `magic`, `skill`, `speed`, `luck`, `defense` and `resistance`. Stat abbreviations and the in-game trait names (such as `"quick"` and `"unlucky"`) are also accepted. The resolved stats appear in `result.fates.avatar_boon` and `result.fates.avatar_bane`. They determine Corrin's Attack and Guard Stance support bonuses and the relevant inherited child bonuses without affecting roster or class selection. The engine assumes support grinding, training, survival and access to enabled content; it validates recruitment order and deadlines.

## Echoes: Shadows of Valentia (FE15)

Use `FE15Options` for the 34 native recruits across Acts 1–5 and the optional Act 6 postgame. The Cipher guests are excluded. The default draft chooses a combined roster and a legal division between Alm and Celica. Require both lords with `require_lords=True`, and optionally count them outside the draft size through `lords_count_toward_size=False`.

```python
from fire_emblem_drafter import FE15, FE15Options, draft

# Any legal division of 16 counted slots.
result = draft(FE15, FE15Options("story", 16, seed=42))

# Exactly 10 Alm and 6 Celica slots, plus both free lords.
result = draft(FE15, FE15Options(
    "story", 16, alm_team_size=10, require_lords=True,
    lords_count_toward_size=False, seed=42,
))

# Story and postgame with a ten-unit Thabes party and randomized classes.
result = draft(FE15, FE15Options(
    "story", 20, include_postlude=True, thabes_size=10,
    randomize_classes=True, pitchfork_count=3,
    allow_dread_fighter_loop=True, include_overclasses=True,
    include_dlc_supports=True, seed=42,
))

# Standalone Act 6 assumes a completed save with the legal recruited roster.
postgame = draft(FE15, FE15Options("act6", 12, thabes_size=10, seed=42))
```

Specify either `alm_team_size` or `celica_team_size` to derive the other from `team_size`, or supply both if they sum to the total. Quotas count the same slots as `team_size` and apply to story drafts. `result.valentia.army_assignments` reports the original army for each selected unit. Use `route_choices={"kliff-army": "kliff-celica", "faye-army": "faye-alm"}` to constrain the flexible villagers. The `desert` route has `recruit-sonya` and `recruit-deen` alternatives. Recruitment requirements and optional battles needed by the chosen roster appear in `result.valentia.recruitment_requirements` and `result.required_chapters`. Undrafted units can fulfill recruitment prerequisites.

Coverage checks mandatory story battles from Act 1 through the final battle, with separate army availability until reunion. The childhood tutorial is exempt, and optional encounters follow the coverage scope. Novis Cemetery precedes Saber's recruitment; the Act 2 Zofia Castle battle uses Celica and Saber, with Conrad as an allied guest. Alm is permitted as a scripted free combatant in the three Act 5 solo fights. With Act 6 enabled, coverage includes the three Archanea sea battles and Thabes; the latter requires at least one selected lord. `thabes_size` is optional and generates an exact subset of 1–10 selected units, including a lord and counting any free lord toward deployment size. The subset appears in `result.valentia.thabes_character_ids`.

Canonical class paths report recruitment classes and ordinary promotions. Villager branch choices remain open unless class randomization is enabled. The options `pitchfork_count` (0–3 available items), `allow_dread_fighter_loop` (one optional reset per unit), and `include_overclasses` are independent. With randomization enabled, the engine selects a legal path using the shared Pitchfork budget and class/gender restrictions. Enabled overclasses are additional possible final classes. Each selected unit has `result.valentia.class_paths` entries containing ordered `steps` and character-specific `spells`, including the class, level and any early-promotion adjustment. Celica and Alm have their respective scripted promotions in Acts 3 and 4. Ordinary spell levels carried across an early promotion use the listed level minus the actual level at promotion plus one. The reported adjustment uses the minimum legal promotion level where it is fixed. Training, survival and access to enabled DLC are assumed.

Directional support records identify the receiver first. `support.bonus("none")` gives the fixed starting bonus (zero if absent), and `support.bonus("A")` gives the full A-rank bonus for a ranked pair. The point thresholds are the displayed cumulative totals, including the automatic point gained at each rank. `unlock_acts` and `maximum_rank` expose rank availability. Same-army pairs may grind repeatable battles, while cross-army pairs are limited to the final battle unless Act 6 is available. With `include_dlc_supports=True`, the additional Rise of the Deliverance support ranks list their unlock maps independently of class DLC.


### Three Houses

FE16 supports all four main campaigns and the standalone seven-chapter Cindered Shadows side story. Use `FE16Options("random", team_size, seed=42)` to select a feasible story campaign uniformly. The optional `campaign_pool` tuple can constrain the choices or include Cindered Shadows. The selected campaign appears in `result.campaign`. Reusing its explicit campaign with the same seed and remaining options reproduces the result.

```python
from fire_emblem_drafter import FE16, FE16Options, draft

result = draft(FE16, FE16Options(
    "random", 12, seed=42,
    campaign_pool=("azure-moon", "verdant-wind"),
    require_lords=True, lords_count_toward_size=False,
    randomize_classes=True, randomize_dancer=True,
    include_ashen_wolves=True, include_dlc_classes=True,
    cindered_shadows_cleared_chapters=4,
))

print(result.campaign, result.three_houses.avatar_gender)
for path in result.three_houses.class_paths:
    print(path.character_id, path.final_class_id, path.skill_targets)
for recruitment in result.three_houses.recruitments:
    print(recruitment.character_id, recruitment.thresholds)
```

Required lords are Byleth and Edelgard, Seteth, Dimitri, or Claude respectively. Cindered Shadows requires Byleth, all three house leaders, and Yuri when lord requirements are enabled. Mandatory story maps and recruitment-critical paralogues (War for the Weak for Dedue) require coverage, including temporary absences and Hunting by Daybreak recruitment restrictions. Byleth may perform monastery recruitment and training when excluded from combat. Recruitment assumes a fresh playthrough with sufficient training, monastery activity and support building. The result reports recruitment windows, Byleth's stat and skill thresholds at available support levels, alternate recruitment, and recruitment-class windows. Optional paralogues include their availability, prerequisites, and additional recruits.

Canonical class paths use character-specific preferred or story-associated development. Randomized classes select a legal final class and then a development path from curated alternatives, respecting gender, exclusive classes, and DLC availability. Certification requirements, seal and level requirements, skill targets, character strengths/weaknesses, budding talents, and spell/combat-art learnsets are returned for each character. The starting class in a path assumes earliest eligible recruitment; later recruitment classes are also reported. Training and individual weapon choices are left to the player.

`randomize_dancer=True` permits one seeded eligible student to become Dancer. Set `dancer_character_id="petra"` to require a particular eligible student; recruitment must occur by the Chapter 9 White Heron Cup. Independent main-campaign DLC flags enable Ashen Wolves, Anna, and DLC classes. Cindered Shadows progress defaults to 7 cleared chapters; DLC classes unlock after Chapter 1, Constance after 2, Balthus after 4, Hapi after 5 and Yuri after 6. Standalone Cindered Shadows uses its fixed roster, preset certifications and skill ranks, and baseline support effects.

Support results report legal rank windows and thresholds, linked attack bonuses, gambit bonuses and adjutant effects. Eligible Byleth S-support partners appear in `result.three_houses.s_support_character_ids` without imposing a marriage or ending.

### Engage

FE17 supports the main story, including optional Jean and Anna recruitment and the independent DLC Emblem Bracelets, Fell Xenologue recruits and Xenologue classes. Alear is the required lord when enabled. The solo prologue permits Alear as a scripted free combatant. Coverage checks all 26 numbered story chapters and paralogues necessary for the draft. Undrafted characters may perform required recruitment talks and story actions.

```python
from fire_emblem_drafter import FE17, FE17Options, draft

result = draft(FE17, FE17Options(
    "story", 5, seed=42,
    randomize_emblems=True,
    randomize_classes=True,
))

for emblem in result.engage.emblems:
    print(emblem.name, emblem.character_id, emblem.usable_story_chapters)

for path in result.engage.class_paths:
    print(path.character_id, path.final_class_id, path.learned_proficiencies, path.steps)
```

The 12 base Emblems are assigned permanently, including all enabled DLC Bracelets as seven additional equipment slots. The seeded distribution gives every team member one Emblem before assigning another, so the example has a 3/3/2/2/2 distribution. A unit can equip one of their assigned Emblems at a time. With both randomization options off, Emblem ownership is left to the player. Class randomization automatically enables permanent ownership.

The result separates freely assignable combat windows, scripted holders (including Chapter 11), and Arena training windows. The six Emblems lost at the end of Chapter 10 retain their owners and become usable again upon recovery. Chapter 22 uses scripted Dark Emblem pickups; normal loadouts resume in Chapter 23. Engage+ is a story ability. Craftable Bond Rings remain available outside the draft.

Randomized classes use each unit's starting proficiencies and Arena training with their own Emblems. Proficiencies remain learned even when the source Emblem is absent. Each path reports the final class's weapon variants and ranks, proficiency sources, required bond levels, level requirements, seals, and a joint class-change schedule. The schedule uses the earliest feasible preparation windows given the tracked seal supply, including the Master Seal chest in Anna's paralogue when required; it assumes the player handles character leveling, gold, and Bond Fragments. Optional seal rewards beyond this schedule can enable earlier changes in play.

`include_dlc_emblems=True` includes all seven DLC Bracelets; the six Divine Paralogues required to obtain them are checked when the Bracelets are assigned. `include_xenologue_recruits=True` enables Nel, Rafal, Zelestia, Gregory and Madeline. `include_xenologue_classes=True` enables Enchanter and Mage Cannoneer, with their separate class-change items. Both Xenologue flags assume completion of the six side-story maps after Chapter 6 by default; set `xenologue_cleared_after_chapter` to an integer from 6 to 25 to delay the rewards (Chapters 10 and 21 are excluded because their following battles are consecutive).

The result includes directional support bonuses, point requirements between successive ranks, and eligible Alear Pact Ring partners. The S bonuses require completing The Connector and giving that partner the sole Pact Ring. Support training and the recipient choice are left to the player.

## Project structure

- `fire_emblem_drafter/models/` contains the shared character, chapter, game, support and route objects.
- `fire_emblem_drafter/games/fe7/` contains FE7-specific data and mechanics.
- `fire_emblem_drafter/games/fe8/` contains FE8 story and postlogue data.
- `fire_emblem_drafter/games/fe9/` contains FE9 story, Trial Maps and Tellius support mechanics.
- `fire_emblem_drafter/games/fe10/` contains FE10 story, army and Tower constraints, and buddy/bond support mechanics.
- `fire_emblem_drafter/games/fe11/` contains FE11 recruitment, survivor constraints, class capacity matching and directional supports.
- `fire_emblem_drafter/games/fe13/` contains FE13 native recruitment, marriage matching, inherited class sets, world-map access and conditional supports.
- `fire_emblem_drafter/games/fe14/` contains Fates routes, recruitment windows, global marriage/friendship feasibility, class inheritance and directional stance bonuses.
- `fire_emblem_drafter/games/fe15/` contains Echoes armies, battle availability, class paths, spell learning, and directional supports.
- `fire_emblem_drafter/games/fe16/` contains Three Houses campaign selection, recruitment, class development, paralogues, skill data and support mechanics.
- `fire_emblem_drafter/games/fe17/` contains Engage recruitment, class paths, Emblem ownership and availability, and directional supports.
- `fire_emblem_drafter/drafting/` contains draft options, results and the shared engine.
- `legacy/fireemblemrandomizer.py` preserves the original script and its existing data for future game implementations.

Run the tests locally with:

```sh
python -m unittest discover -s tests -v
```

### Regression fixtures and code coverage

Install the development test extra and run the suite with combined line and branch coverage:

```sh
python -m pip install ".[test]"
python -m coverage run -m unittest discover -s tests -v
python -m coverage report
python -m coverage xml
```

The coverage configuration measures the production `fire_emblem_drafter` package and requires at least 95% combined coverage. CI also requires at least 90% in each of the common contract, draft engine and Fortune’s Weave budget, class, drafting and support modules. The Python 3.8 and 3.12 jobs upload a coverage XML report.

The 69 fixed-seed JSON snapshots under `tests/fixtures/drafts/` capture all supported campaigns, optional game modes and representative special rules. Each contains its draft options, the complete structured result, and derived summary values. CI compares them using two different Python hash seeds and verifies that legacy options produce identical results to matching game-specific options.

The release stress gate checks 80 seeds per campaign (2,240 drafts), including shared option interactions, coverage scopes, class legality, support eligibility, and resource invariants. The test suite also compares small solver problems against exhaustive reference solutions. CI installs both the wheel and source distribution independently on Linux and Windows and runs the Python examples in this README against each installation.

Run the snapshot checks alone with:

```sh
python -m unittest tests.test_snapshots -v
```

When a deliberate behavior change requires updating expected outputs, regenerate the fixtures explicitly and review their diff before committing:

```sh
python -m tests.test_snapshots --update-snapshots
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
- [Serenes Forest — Recruitment classes](https://serenesforest.net/the-sacred-stones/characters/base-stats/)
- [Serenes Forest — Promotion branches](https://serenesforest.net/the-sacred-stones/classes/introduction/)
- [Fire Emblem Wiki — Trainee promotion paths](https://fireemblemwiki.org/wiki/Class_change/Game_Boy_Advance_games)
- [Serenes Forest — Super trainee unlock](https://serenesforest.net/the-sacred-stones/miscellaneous/super-trainees/)

## FE9 sources

- [Serenes Forest — Recruitment](https://serenesforest.net/path-of-radiance/characters/recruitment/)
- [Fire Emblem Wiki — Availability chart](https://fireemblemwiki.org/wiki/Availability_chart/Path_of_Radiance)
- [Fire Emblem Wiki — Chapter list](https://fireemblemwiki.org/wiki/List_of_chapters_in_Fire_Emblem:_Path_of_Radiance)
- [Serenes Forest — Support compatibility and thresholds](https://serenesforest.net/path-of-radiance/characters/supports/)
- [Fire Emblem Wiki — Affinity and innate bonuses](https://fireemblemwiki.org/wiki/Support_bonuses_in_Fire_Emblem:_Path_of_Radiance)
- [Serenes Forest — Trial Maps](https://serenesforest.net/path-of-radiance/miscellaneous/trial-maps/)
- [Fire Emblem Wiki — Affinities](https://fireemblemwiki.org/wiki/Affinity)
- [Serenes Forest — Recruitment classes and promotions](https://serenesforest.net/path-of-radiance/classes/introduction/)

## FE10 sources

- [Fire Emblem Wiki — Chapter list](https://fireemblemwiki.org/wiki/List_of_chapters_in_Fire_Emblem:_Radiant_Dawn)
- [Fire Emblem Wiki — Availability, army allocation and Tower deployment](https://fireemblemwiki.org/wiki/Availability_chart/Radiant_Dawn)
- [Serenes Forest — Recruitment](https://serenesforest.net/radiant-dawn/characters/recruitment/)
- [Serenes Forest — Re-recruitment](https://serenesforest.net/radiant-dawn/characters/re-recruitment/)
- [Serenes Forest — Character affinities](https://serenesforest.net/radiant-dawn/characters/other-data/)
- [Serenes Forest — Buddy supports](https://serenesforest.net/radiant-dawn/characters/supports/buddy-supports/)
- [Serenes Forest — Bond supports](https://serenesforest.net/radiant-dawn/characters/supports/bond-supports/)
- [Serenes Forest — Data transfer](https://serenesforest.net/radiant-dawn/miscellaneous/data-transfer/)

## FE11 sources

- [Serenes Forest — Recruitment](https://serenesforest.net/shadow-dragon/characters/recruitment/)
- [Serenes Forest — Directional support bonuses](https://serenesforest.net/shadow-dragon/characters/support-bonus/)
- [Serenes Forest — Gaiden chapters](https://serenesforest.net/shadow-dragon/miscellaneous/gaiden-chapters/)
- [Serenes Forest — Reclassing](https://serenesforest.net/shadow-dragon/classes/reclassing/)
- [Fire Emblem Wiki — Chapter list](https://fireemblemwiki.org/wiki/List_of_chapters_in_Fire_Emblem:_Shadow_Dragon)
- [Fire Emblem Wiki — Reclass family capacities](https://fireemblemwiki.org/wiki/Reclass)
- [Fire Emblem Wiki — Prologue II](https://fireemblemwiki.org/wiki/Prologue_II)
- [Fire Emblem Wiki — Prologue IV](https://fireemblemwiki.org/wiki/Prologue_IV)

## FE13 sources

- [Serenes Forest — Recruitment](https://serenesforest.net/awakening/characters/recruitment/main-story/)
- [Serenes Forest — Children](https://serenesforest.net/awakening/characters/children/)
- [Serenes Forest — Class sets](https://serenesforest.net/awakening/characters/class-sets/)
- [Fire Emblem Wiki — Inheritance and class substitutions](https://fireemblemwiki.org/wiki/Inheritance)
- [Serenes Forest — Support growth](https://serenesforest.net/awakening/characters/supports/support-growth/)
- [Serenes Forest — Support basics and Chrom's marriage deadline](https://serenesforest.net/awakening/characters/supports/support-basics/)
- [Fire Emblem Wiki — Parent and sibling supports](https://fireemblemwiki.org/wiki/List_of_supports_in_Fire_Emblem_Awakening)
- [GameFAQs — Family support point increments](https://gamefaqs.gamespot.com/boards/643003-fire-emblem-awakening/68507956)
- [Serenes Forest — Dual System](https://serenesforest.net/awakening/miscellaneous/dual-system/)
- [Serenes Forest — Pair Up](https://serenesforest.net/awakening/miscellaneous/pair-up/)
- [Serenes Forest — Paralogue unlocks and world-map access](https://serenesforest.net/awakening/miscellaneous/gaiden-chapters/)
- [Fire Emblem Wiki — Chapter list](https://fireemblemwiki.org/wiki/List_of_chapters_in_Fire_Emblem_Awakening)
- [Serenes Forest — DLC class-change items](https://serenesforest.net/awakening/miscellaneous/item-locations/items/)
- [Nintendo — SpotPass discontinued](https://en-americas-support.nintendo.com/app/answers/detail/a_id/403/p/172/c/120)

## FE14 sources

- [Serenes Forest — Birthright recruitment](https://serenesforest.net/fire-emblem-fates/hoshidan-characters/recruitment/)
- [Serenes Forest — Conquest recruitment](https://serenesforest.net/fire-emblem-fates/nohrian-characters/recruitment/)
- [Serenes Forest — Revelation recruitment](https://serenesforest.net/fire-emblem-fates/revelation/character-recruitment/)
- [Fire Emblem Wiki — Chapter list](https://fireemblemwiki.org/wiki/List_of_chapters_in_Fire_Emblem_Fates)
- [Fire Emblem Wiki — My Castle Invasions](https://fireemblemwiki.org/wiki/My_Castle#Invasions)
- [Fire Emblem Wiki — Kaze's survival](https://fireemblemwiki.org/wiki/Kaze)
- [Serenes Forest — Class-changing and borrowing](https://serenesforest.net/fire-emblem-fates/hoshidan-classes/class-changing/)
- [Serenes Forest — Hoshidan class sets](https://serenesforest.net/fire-emblem-fates/hoshidan-characters/class-sets/)
- [Serenes Forest — Nohrian class sets](https://serenesforest.net/fire-emblem-fates/nohrian-characters/class-sets/)
- [Serenes Forest — Parallel classes](https://serenesforest.net/fire-emblem-fates/classes/parallel-classes/)
- [Fire Emblem Wiki — Inheritance](https://fireemblemwiki.org/wiki/Inheritance#Fates)
- [Fire Emblem Wiki — Shigure's inherited class sets](https://fireemblemwiki.org/wiki/Shigure/Stats)
- [Serenes Forest — Birthright supports](https://serenesforest.net/fire-emblem-fates/hoshidan-characters/supports/)
- [Serenes Forest — Conquest supports](https://serenesforest.net/fire-emblem-fates/nohrian-characters/supports/)
- [Serenes Forest — Revelation supports](https://serenesforest.net/fire-emblem-fates/revelation/supports/)
- [Serenes Forest — Support growth](https://serenesforest.net/fire-emblem-fates/hoshidan-characters/supports/support-growth/)
- [Serenes Forest — Support bonuses](https://serenesforest.net/fire-emblem-fates/revelation/supports/support-bonus/)
- [Serenes Forest — Pair Up bonuses](https://serenesforest.net/fire-emblem-fates/hoshidan-characters/pair-up-stats/)
- [Fire Emblem Wiki — Corrin boon/bane Pair Up bonuses](https://fireemblemwiki.org/wiki/Corrin/Stats#Pair_Up_bonuses)
- [Serenes Forest — DLC ownership rewards](https://serenesforest.net/fire-emblem-fates/miscellaneous/downloadable-content/)
- [Serenes Forest — DLC maps and class item limits](https://serenesforest.net/fire-emblem-fates/miscellaneous/downloadable-content/maps/)

## FE15 sources

- [Serenes Forest — Recruitment](https://serenesforest.net/fire-emblem-echoes-shadows-valentia/characters/recruitment/)
- [Serenes Forest — World map](https://serenesforest.net/fire-emblem-echoes-shadows-valentia/miscellaneous/world-map/)
- [Fire Emblem Wiki — Story and Act 6 map list](https://fireemblemwiki.org/wiki/Act_6)
- [Fire Emblem Wiki — Duma Temple and solo battles](https://fireemblemwiki.org/wiki/Together_to_the_End/Duma_Temple)
- [Fire Emblem Wiki — Thabes deployment](https://fireemblemwiki.org/wiki/Act_6/Thabes_Labyrinth)
- [GameFAQs — Zofia Castle battle](https://gamefaqs.gamespot.com/3ds/204443-fire-emblem-echoes-shadows-of-valentia/faqs/75674/act-two-scene-fourteen-zofia-castle)
- [Serenes Forest — Class change](https://serenesforest.net/fire-emblem-echoes-shadows-valentia/classes/class-change/)
- [Serenes Forest — Learned spells](https://serenesforest.net/fire-emblem-echoes-shadows-valentia/characters/learned-spells/)
- [Serenes Forest — Support bonuses](https://serenesforest.net/fire-emblem-echoes-shadows-valentia/characters/support-bonus/)
- [Serenes Forest — DLC supports](https://serenesforest.net/fire-emblem-echoes-shadows-valentia/characters/support-bonus/dlc/)
- [Serenes Forest — Pitchforks and DLC maps](https://serenesforest.net/fire-emblem-echoes-shadows-valentia/miscellaneous/downloadable-content/maps/)
- [Fire Emblem Wiki — Overclass spells](https://fireemblemwiki.org/wiki/Downloadable_content_in_Fire_Emblem_Echoes%3A_Shadows_of_Valentia)


## FE16 sources

- [Fire Emblem Wiki: Three Houses chapters](https://fireemblemwiki.org/wiki/List_of_chapters_in_Fire_Emblem%3A_Three_Houses), [characters](https://fireemblemwiki.org/wiki/List_of_characters_in_Fire_Emblem%3A_Three_Houses), [supports and individual rank windows](https://fireemblemwiki.org/wiki/List_of_supports_in_Fire_Emblem%3A_Three_Houses), [Cindered Shadows](https://fireemblemwiki.org/wiki/Cindered_Shadows), and [adjutants](https://fireemblemwiki.org/wiki/Adjutant).
- [Serenes Forest recruitment](https://serenesforest.net/three-houses/characters/recruitment/), [skill levels](https://serenesforest.net/three-houses/characters/skill-levels/), [budding talents](https://serenesforest.net/three-houses/characters/budding-talents/), [learned spells](https://serenesforest.net/three-houses/characters/learned-spells/), [learned abilities and arts](https://serenesforest.net/three-houses/characters/learned-abilities-arts/), and [classes](https://serenesforest.net/three-houses/classes/detailed-view/).
- [Triangle Attack recruitment](https://fe16.triangleattack.com/recruitment), [paralogues](https://fe16.triangleattack.com/paralogues), and [class data](https://fe16.triangleattack.com/classes/dlc).
- [FE3H support points](https://www.fe3h.com/support_points) and [linked attacks](https://www.fe3h.com/linked_attacks).


## FE17 sources

- [Triangle Attack recruitment](https://fe17.triangleattack.com/recruitment), [characters](https://fe17.triangleattack.com/characters), and [classes](https://fe17.triangleattack.com/classes).
- [Serenes Forest Emblem acquisition](https://serenesforest.net/engage/emblems/how-to-obtain/), [paralogues](https://serenesforest.net/engage/miscellaneous/paralogues/), [class weapon data](https://serenesforest.net/engage/classes/other-data/), and [item shop stock](https://serenesforest.net/engage/somniel/item-shop/).
- [Serenes Forest support list](https://serenesforest.net/engage/characters/support-list/) and [directional support bonuses](https://serenesforest.net/engage/characters/support-bonus/).
- [Fire Emblem Wiki chapter list](https://fireemblemwiki.org/wiki/List_of_chapters_in_Fire_Emblem_Engage), [proficiencies](https://fireemblemwiki.org/wiki/Proficiency), [DLC content](https://fireemblemwiki.org/wiki/Downloadable_content_in_Fire_Emblem_Engage), and [Chapter 22](https://fireemblemwiki.org/wiki/The_Fell_%26_the_Divine).


## Fortune's Weave

The four Flame Lord campaigns cover Parts I and II. Salvation is a separate Part III campaign. Seeded random campaign selection considers the four Flame Lords, optionally narrowed through `campaign_pool`. A forced automatic or mandatory tutorial recruit consumes one team slot. Required lords follow the shared lord-counting option.

```python
from fire_emblem_drafter import FE18, FE18Options, draft

result = draft(FE18, FE18Options(
    "random", 8, seed=42,
    require_lords=True,
    require_auto_recruits=True,
    require_recruit_supports=True,
    randomize_classes=True,
))

for recruit in result.fortunes_weave.recruitments:
    print(recruit.character_id, recruit.first_contact_date,
          recruit.planned_chapter, recruit.planned_date, recruit.items)

salvation = draft(FE18, FE18Options(
    "salvation", 8, prior_drafts=(result,),
    randomize_classes=True, include_limited_classes=True, seed=42,
))
```

- `require_recruit_supports` requires at least one reachable support conversation with another drafted character or required free lord for each optional recruit. Ordinary combat bonds and conversation ranks are reported separately.
- `randomize_classes` returns a final class, development steps, certification ranks, class role and personal learnset. `include_limited_classes` permits the Dancer and Divine classes where available, with unique final assignments.
- The default assumes prior completion of the four Flame Lord routes and shared quests. `fresh_start=True` removes those assumptions. Explicit `starting_gold`, `starting_inventory`, `starting_support_points`, `starting_renown_points`, `completed_quests` and `completed_routes` can describe an actual save.
- Salvation supports independent prior route rosters via `prior_recruits` or earlier results via `prior_drafts`. Resources for Salvation are assumed available independently of earlier results.
- First-contact dates use the published day or month when available. Planned dates use all five documented campaign calendars, with separate free-time windows where story battles interrupt the chapter. Quest acceptance windows and completion deadlines are reported separately. Exact first-contact hours and some in-game events remain unverified.
- `budget` reports scheduled expenses, rewards, free turns, remaining resources, quest completion chapters and conditional acquisitions. Preparation routes use Renown; Salvation reports Relief Points separately. Gift gains use documented preference and rarity rules. The scheduler selects source-backed gifts when available, budgets a conservative meal gain using pair affinity and Renown, and uses the weekly menu limit and dated dining prices. Capital meals and temple audiences consume no free-action turns. Exact weekly meal preferences, gift rarity/stock, hidden road opening conditions and random gathering remain conditional. Both the full road graph and documented carriage connections contribute to travel estimates, with known checkpoint restrictions, travel fares and conservative round trips. A conditional budget is marked `verified=False` and supplies the assumptions to check during play. The solver uses seeded bounded roster sampling and conservative scheduling; it may reject a draft that is achievable with a different schedule.
- Peppe, Klapka and Anna have complete native weapon, magic and Authority rank learnsets. Anna requires the Part I Golden Secret completion and 120,000G at her Part III shop. Use `item_purchase_discount=10`, `20` or `30` and `dining_discount=20` or `40` if the corresponding Boons of Salvation are unlocked. Set `anna_shop_cleared=True` to describe a save where the shop has already been bought out. Temple restoration materials and known class request prerequisites are included in the budget.
- Coverage includes mandatory story battles and prerequisite quest battles for selected recruits and certifications. Required recruitment interactions may be performed by undrafted units.

### FE18 data sources

- [Anna's Notebook](https://annasnotebook.net/en/) — route walkthroughs, support formulas, character profiles, class requirements, quests and shop inventories.
- [Yu Phas's Temple](https://yuphastemple.com/calendar/) — calendar dates and paralogue acceptance windows, rank tables and quest requirements.
- [Fire Emblem Archive](https://fire-emblem.app/en/fe18/maps) and [published world map records](https://github.com/Antiadvocate/fefw-editor/blob/main/map_spots.json) — named locations, road types, carriage fares and map node adjacency.
- [Fortune's Weave Collections](https://github.com/LPegasus/fe-fortune-s-weave/blob/main/data/gifts.json) — corroborating character gift preferences.

Cross-game chapter coverage and draft semantics were standardized in [issue #29](https://github.com/bolanderc/fire_emblem_drafter/issues/29).
