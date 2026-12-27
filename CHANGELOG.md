# Changelog

## [Unreleased]

## [1.1.0] - 2026-12-26

### Added

- Fortune's Weave full proficiency learnsets for Peppe, Klapka and Anna, and source-backed gift choices for 55 characters.
- A road graph of 864 map nodes, 954 connections and published carriage fares with route-dependent checkpoint rules; conditional recruitment and quest travel estimates.
- All five campaign calendars with split free-time windows, separate paralogue acceptance and completion dates, temple reconstruction materials and Salvation Relief Points.
- Options for unlocked item and dining discounts and previous completion of Anna's shop buyout.

### Fixed

- Use documented support point multipliers, calendar-sensitive meal prices, zero-turn capital dining and individual temple audience limits.
- Enforce the Anna shop buyout cost, correct late-joining character availability and account for additional recruitment, quest-chain and class unlock prerequisites.
- Prevent failed quest attempts from consuming partial resources and ensure activities fit within each free-time period.

## [1.0.0] - 2026-12-26

### Added

- A release matrix for every supported campaign and shared-option combinations, 2,240 seeded stress drafts, and exhaustive small-game solver reference checks.
- Executable documentation, clean wheel and source distribution installation checks, and cross-platform Python compatibility CI.
- A 95% combined coverage gate and 90% minimum for individual critical solver modules.
- Quest completion chapters in Fortune’s Weave budget reports.

### Fixed

- Require a simultaneous support and route witness when a draft has mutually exclusive routes.
- Prevent a Fortune’s Weave class certification from using a quest or key scheduled for a later chapter; report prerequisite battles at their planned completion chapter.
- Provide the imports needed to execute the standalone README examples.

## [0.12.0] - 2026-12-26

### Added

- Shared random campaign selection, retainer requirements, optional-recruit support requirements, and coverage scopes for all supported games.
- Campaign-specific core companion lists independent of automatic recruitment, with Shadow Dragon casualty-aware selection.
- Common coverage reasons, scripted free combatants, eligible support partners, and consistent coverage feasibility reporting.

### Changed

- Default coverage now checks mandatory maps and draft prerequisites. Optional maps remain visible.
- Scripted solo/tutorial battles permit their designated characters as free combatants, including Micaiah and the Black Knight in Radiant Dawn 1-9.
- Required lords follow the same free-slot policy across games; internal solver selections still consume counted slots.
- Game-specific option objects and historical positional constructors remain supported.
- Six additional fixed-seed snapshots and common contract tests, including all eleven games.

## [0.11.0] - 2026-12-26

### Added

- Fortune's Weave (FE18), four Flame Lord campaigns, standalone Salvation and seeded random route selection.
- Optional forced automatic/tutorial recruits and reachable conversation partners, required-map coverage, recruitment requirements, dates and item sources.
- Canonical and randomized class development, certification ranks, personal learnsets and unique limited final classes.
- Shared resource scheduling with conditional acquisition and travel assumptions, fresh-start configuration and prior draft imports for Salvation.
- Seven fixed-seed snapshots, game-specific regression tests and installed-package CI coverage.
- Cross-game drafting consistency follow-up in issue #29.

## [0.10.0] - 2026-12-26

### Added

- Engage (FE17), with 36 base-game and five optional Fell Xenologue characters, story recruitment and required-map coverage.
- Seeded permanent Emblem ownership with balanced assignments across the drafted team, temporary ring loss and recovery, forced pairings and optional DLC Bracelets.
- Canonical and randomized class paths constrained by owned Emblems' timed weapon proficiencies, level requirements and shared seal supply; optional Enchanter and Mage Cannoneer.
- 231 support pairs with directional bonuses and point requirements, plus Pact Ring choices.
- Six fixed-seed Engage snapshots, class legality and ring availability regressions, and installed-package CI checks.

## [0.9.0] - 2026-12-23

### Added

- Three Houses (FE16), with 40 native draft slots, all four main routes and standalone Cindered Shadows.
- Seeded random selection among feasible campaigns, configurable campaign pool, route-specific lord and map coverage rules, exact recruitment thresholds, deadlines and return chapters.
- Canonical and seeded randomized class development, certification skill targets, personal learnsets, budding talents, optional Dancer, and independent DLC recruit and class options.
- Route-aware support rank windows, linked attack, gambit and adjutant bonuses, and eligible Byleth S supports.
- Nine fixed-seed FE16 snapshots, recruitment and class legality regressions, and installed-package CI checks.

## [0.8.0] - 2026-12-23

### Added

- Shadows of Valentia (FE15) with 34 native recruits, Acts 1–5, combined story and Act 6, and standalone Act 6 drafts.
- Optional exact Alm and Celica army sizes, flexible Kliff and Faye recruitment, mutually exclusive Sonya and Deen, recruitment prerequisites, and mandatory-map coverage including Alm's solo gauntlet.
- Optional Thabes deployment subset with a legal lord and a maximum of ten units.
- Seeded Villager promotions, limited Pitchfork reclassing, Dread Fighter loops, overclasses, and character-specific spell learning levels.
- Directional innate and ranked support bonuses, rank thresholds and unlock acts, plus optional Rise of the Deliverance supports.
- Four FE15 fixed-seed snapshots, coverage and class legality regressions, and installed-package CI checks.

## [0.7.1] - 2026-12-22

### Added

- Seeded random Corrin boon and bane selection with individually configurable traits, preserving roster and class selection.
- All 56 legal boon/bane combinations for Fates Attack and Guard Stance bonuses, including conditional bonuses inherited by children.

### Changed

- Fates results report the selected traits and their actual support bonuses. Updated fixed-seed Fates snapshots and added regression tests.

## [0.7.0] - 2026-12-22

### Added

- Fates (FE14) supports Birthright, Conquest and Revelation, including route-specific recruitment, temporary guests, Castle Invasions, child paralogues and optional DLC Anna.
- Globally feasible marriage and directional friendship choices, configurable parent and lord policies, and public relationship validation.
- Seeded Corrin talent and class paths, inherited and borrowed class access, route-specific noble promotions, ownership bonuses and limited DLC class items.
- Directional Attack Stance and Guard Stance bonuses, with conditional child and family support data.
- Seven Fates fixed-seed snapshots and regression tests for recruitment, family matching and class constraints.

## [0.6.0] - 2026-12-21

### Added

- Awakening (FE13) with 43 base-game recruits, six optional native SpotPass recruits, map coverage, and independently optional DLC classes.
- Configurable parent-drafting policies, marriage feasibility matching, conditional parent choices, and validation of complete or partial player marriage plans.
- Gender-aware class sets, inherited class access, Morgan's conditional recruitment class, legal seeded reclass and promotion assignments, and DLC class unlock maps.
- C/B/A/S support pools with conditional family relationships, Dual Support and Pair Up bonus calculations.
- Five fixed-seed Awakening snapshots and marriage, class, coverage and validation regression tests.

## [0.5.2] - 2026-12-21

### Added

- `BaseDraftOptions` and game-specific `FE7Options`, `FE8Options`, `FE9Options`, `FE10Options`, and `FE11Options` dataclasses with only the applicable settings.
- Validation of matching game/options types, installed-package checks using the new options, and equivalence tests against all 25 existing fixed-seed snapshots.

### Changed

- The draft entry point normalizes legacy `DraftOptions` to the applicable game options. The legacy constructor, serialized inputs, and existing draft results remain compatible.

## [0.5.1] - 2026-12-20

### Added

- FE8 canon recruitment classes and seeded branching promotions, including both promotion stages for trainees. Extra trainee branches require `both_routes_cleared=True`.
- FE9 canon recruitment classes and fixed promotions, with optional randomization of Paladin and Sage promotion weapon choices.
- Reusable promotion branches, character-specific promotion eligibility, intermediate promotion classes and selected promotion weapon types.
- Three fixed-seed promotion snapshots and regression checks for legal paths, unlocks and seed stability.

## [0.5.0] - 2026-12-20

### Added

- Shadow Dragon (FE11), with 59 named characters, Normal and Hard campaigns, and chapter-by-chapter coverage.
- Optional gaiden recruitment, survivor limits, legal Normal prologue casualties, and mutually exclusive recruits.
- Reusable class definitions, canon class assignments and seeded class randomization that respects recruitment tiers and chapter-specific family capacities.
- Directional FE11 supports with starting points, chapter thresholds, rank bonuses and theoretical maximum ranks.
- Five FE11 fixed-seed result snapshots, feasibility regression tests, and an installed-package CI smoke test.

### Changed

- Structured draft results include class assignments and prologue casualties. Support records include directional status, starting points and maximum rank. Existing FE7–FE10 seeded teams and support results are preserved.

## [0.4.1] - 2026-12-20

### Added

- Seventeen fixed-seed JSON snapshots across FE7–FE10 capturing complete representative draft results and checking them in CI with different Python hash seeds.
- Combined line and branch coverage for the production package, with a 90% minimum enforced on both supported CI Python versions and downloadable XML reports.
- Additional model and option validation tests, support-calculation error tests, and exhaustive reference checks for the bounded quota search and Radiant Dawn army matching.

## [0.4.0] - 2026-12-20

### Added

- Radiant Dawn's 73 playable character records and 43 maps, including temporary guests, re-recruitment, and optional New Game+ units.
- Part III defection routes and simultaneous Part IV army coverage using a bounded distinct-unit matching search.
- Configurable protagonist/commander lord scope and an optional legal Tower subset with late arrivals.
- Radiant Dawn buddy affinity bonuses, the starting A support, 43 default playable-character bonds, and FE9 A-support transfers.
- FE10 regression tests and installed-package CI smoke test.

### Changed

- Shared chapter coverage search supports minimum-count constraints as well as single-unit coverage.

## [0.3.0] - 2026-12-19

### Added

- Path of Radiance support with 46 potential story recruits and 34 playable story maps.
- Black Knight and royal laguz recruitment restrictions, including the two-character Black Knight map.
- All 68 ranked supports with Tellius affinity bonuses and shared chapter thresholds, plus 30 innate support effects.
- Combined and standalone Trial Map drafting with six maps, five bonus characters, and clear-count, difficulty and GBA-link requirements.
- FE9 regression tests and installed-package CI smoke test.

## [0.2.0] - 2026-12-19

### Added

- Sacred Stones support for all 33 permanent story characters, both routes, and 83 support pairings.
- Optional Creature Campaign postlogue and standalone postgame drafting with all ten bonus characters and their unlock requirements.
- Chapter-by-chapter coverage reports for FE7 and FE8, including temporary departures, returning characters and free guests.
- Bounded chapter-coverage search and postgame starter validation.
- Regression tests covering both games and CI smoke tests for the installed FE8 package.

### Changed

- Require one usable drafted character or required free lord per reachable story map by default. Set `require_chapter_coverage=False` for the previous unrestricted story drafting behavior.
- Compatible routes now account for map coverage as well as recruitment restrictions.
- Share the GBA support bonus calculation between FE7 and FE8.

## [0.1.0] - 2026-12-19

### Added

- Shared Python models for games, characters, chapters, supports and route restrictions.
- FE7 game data for Lyn, Eliwood and Hector, with an optional Lyn prelude for either main campaign.
- Random, reproducible team drafts with optional required and excluded characters, required lords, and two lord-counting policies.
- Route compatibility reporting, including mutually exclusive recruits, Hector-only characters, and required side chapters.
- All 115 FE7 support pairings, affinities, and C/B/A support bonuses.
- Structured draft results separating counted selections from free units.
- Automated tests, GitHub Actions CI, package metadata, and usage documentation.

### Changed

- Game and campaign selection are explicit. The Python API returns a result for optional reporting by callers.
- Ninian and Nils share one draft slot, and Merlinus is a free unit in main campaigns.
- The original randomizer and its local modifications are retained under `legacy/` for future migrations of other games.
