# Changelog

## [Unreleased]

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
