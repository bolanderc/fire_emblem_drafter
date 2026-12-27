"""Exact fixed-seed draft results for every supported campaign."""

import json
import sys
import unittest
from dataclasses import asdict
from pathlib import Path

from fire_emblem_drafter import FE7, FE8, FE9, FE10, FE11, FE13, FE14, FE15, FE16, FE17, FE18, DraftOptions, FE13Options, FE14Options, FE15Options, FE16Options, FE17Options, FE18Options, draft


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "drafts"

# Keep the cases explicit so that the inputs are reviewable alongside fixture
# changes. The installed-package CI examples use these same options.
CASES = (
    ("fe7-lyn", FE7, DraftOptions("lyn", 8, require_lords=True, seed=42)),
    ("fe7-eliwood", FE7, DraftOptions("eliwood", 12, seed=42)),
    ("fe7-hector", FE7, DraftOptions("hector", 12, seed=42)),
    ("fe7-eliwood-lyn", FE7, DraftOptions(
        "eliwood", 12, include_lyn=True, require_lords=True,
        lords_count_toward_size=False, required_characters=("ninian",), seed=42,
    )),
    ("fe7-hector-lyn", FE7, DraftOptions(
        "hector", 12, include_lyn=True, required_characters=("geitz", "harken"), seed=42,
    )),
    ("fe8-eirika", FE8, DraftOptions("eirika", 12, seed=42)),
    ("fe8-ephraim", FE8, DraftOptions("ephraim", 12, seed=42)),
    ("fe8-creature", FE8, DraftOptions(
        "creature-campaign", 12, required_characters=("lyon",), seed=42,
    )),
    ("fe8-eirika-creature", FE8, DraftOptions(
        "eirika", 12, include_postlude=True, required_characters=("orson",),
        require_lords=True, lords_count_toward_size=False, seed=42,
    )),
    ("fe8-ephraim-creature", FE8, DraftOptions("ephraim", 12, include_postlude=True, seed=42)),
    ("fe8-randomized", FE8, DraftOptions(
        "eirika", 12, required_characters=("ross", "amelia", "ewan"), randomize_classes=True, seed=42,
    )),
    ("fe8-super-trainees", FE8, DraftOptions(
        "ephraim", 12, required_characters=("ross", "amelia", "ewan"), randomize_classes=True,
        both_routes_cleared=True, seed=42,
    )),
    ("fe9-story", FE9, DraftOptions("story", 12, seed=42)),
    ("fe9-randomized", FE9, DraftOptions(
        "story", 12, required_characters=("oscar", "kieran", "astrid", "makalov", "soren", "ilyana", "tormod"),
        randomize_classes=True, seed=42,
    )),
    ("fe9-trials", FE9, DraftOptions(
        "trial-maps", 12, completed_story_clears=15, difficulty="hard",
        linked_gba_games=("fe7", "fe8"), required_characters=("ashnard", "petrine"),
        seed=42,
    )),
    ("fe9-story-trials", FE9, DraftOptions("story", 12, include_postlude=True, seed=42)),
    ("fe9-expanded-trials", FE9, DraftOptions(
        "story", 12, include_postlude=True, completed_story_clears=5,
        difficulty="hard", linked_gba_games=("fe7", "fe8"),
        required_characters=("jill", "shiharam"),
        route_choices={"black-knight": "nasir", "royal-laguz": "tibarn"}, seed=42,
    )),
    ("fe10-story", FE10, DraftOptions("story", 15, seed=42)),
    ("fe10-tower", FE10, DraftOptions("story", 20, tower_size=12, new_game_plus=True, seed=42)),
    ("fe10-advanced", FE10, DraftOptions(
        "story", 20, include_tower=True, new_game_plus=True, require_lords=True,
        lords_count_toward_size=False,
        required_characters=("pelleas", "nasir", "gareth", "lehran", "oscar", "tanith", "jill", "zihark"),
        route_choices={"jill-defection": "jill-stay", "zihark-defection": "zihark-early"},
        transferred_a_supports=(("oscar", "tanith"),), seed=42,
    )),
    ("fe11-hard", FE11, DraftOptions("hard", 12, seed=42)),
    ("fe11-hard-randomized", FE11, DraftOptions("hard", 12, randomize_classes=True, seed=42)),
    ("fe11-normal", FE11, DraftOptions(
        "normal", 12, required_characters=("frey", "norne"), seed=42,
    )),
    ("fe11-normal-gaidens-randomized", FE11, DraftOptions(
        "normal", 12, include_gaidens=True, randomize_classes=True,
        required_characters=("frey", "norne", "athena", "horace", "etzel", "ymir"),
        require_lords=True, lords_count_toward_size=False, seed=42,
    )),
    ("fe11-hard-nagi", FE11, DraftOptions(
        "hard", 15, include_gaidens=True, randomize_classes=True,
        required_characters=("nagi", "athena", "horace", "etzel", "ymir"),
        route_choices={"finale": "nagi"}, seed=42,
    )),
    ("fe13-story", FE13, FE13Options("story", 12, seed=42)),
    ("fe13-no-children", FE13, FE13Options(
        "story", 12, include_children=False, require_lords=True, lords_count_toward_size=False, seed=42,
    )),
    ("fe13-both-parents", FE13, FE13Options(
        "story", 7, required_characters=("lucina", "cynthia", "severa"), parent_draft_policy="both",
        required_marriages=(("chrom", "sumia"), ("cordelia", "gregor")), seed=42,
    )),
    ("fe13-random-children", FE13, FE13Options(
        "story", 12, required_characters=("morgan", "severa"), avatar_gender="male", randomize_classes=True, seed=42,
    )),
    ("fe13-spotpass-dlc", FE13, FE13Options(
        "story", 15, required_characters=("priam", "morgan"), include_spotpass_paralogues=True,
        include_dlc_classes=True, randomize_classes=True, seed=42,
    )),
    ("fe14-birthright", FE14, FE14Options("birthright", 12, seed=42)),
    ("fe14-conquest", FE14, FE14Options("conquest", 12, seed=42)),
    ("fe14-revelation", FE14, FE14Options("revelation", 12, seed=42)),
    ("fe14-kaze-midori", FE14, FE14Options(
        "birthright", 12, required_characters=("kaze", "midori"), seed=42,
    )),
    ("fe14-conquest-no-children", FE14, FE14Options(
        "conquest", 12, include_children=False, randomize_classes=True, require_lords=True,
        lords_count_toward_size=False, required_characters=("shura",),
        avatar_boon="magic", avatar_bane="luck", seed=42,
    )),
    ("fe14-revelation-relationships", FE14, FE14Options(
        "revelation", 20, randomize_classes=True, include_partner_seals=True,
        include_friendship_seals=True, parent_draft_policy="both", seed=42,
    )),
    ("fe14-dlc", FE14, FE14Options(
        "revelation", 15, randomize_classes=True, include_dlc_classes=True, include_dlc_anna=True,
        owned_campaign_count=3, required_characters=("anna",), seed=42,
    )),
    ("fe15-story", FE15, FE15Options("story", 16, seed=42)),
    ("fe15-army-quotas", FE15, FE15Options("story", 16, alm_team_size=10, require_lords=True,
        lords_count_toward_size=False, required_characters=("faye", "kliff", "sonya"),
        route_choices={"faye-army": "faye-celica", "kliff-army": "kliff-alm"}, seed=42)),
    ("fe15-act6", FE15, FE15Options("act6", 12, thabes_size=10, seed=42)),
    ("fe15-story-act6", FE15, FE15Options("story", 20, include_postlude=True, thabes_size=10,
        randomize_classes=True, pitchfork_count=3, allow_dread_fighter_loop=True, include_overclasses=True,
        include_dlc_supports=True, required_characters=("faye", "lukas", "forsyth", "saber", "zeke"), seed=42)),
    ("fe16-crimson-flower", FE16, FE16Options("crimson-flower", 12, seed=42)),
    ("fe16-silver-snow", FE16, FE16Options("silver-snow", 12, require_lords=True, lords_count_toward_size=False, seed=42)),
    ("fe16-azure-moon", FE16, FE16Options("azure-moon", 12, required_characters=("dedue",), seed=42)),
    ("fe16-verdant-wind", FE16, FE16Options("verdant-wind", 12, seed=42)),
    ("fe16-cindered-shadows", FE16, FE16Options("cindered-shadows", 8, randomize_classes=True, seed=42)),
    ("fe16-random", FE16, FE16Options("random", 12, randomize_classes=True, seed=42)),
    ("fe16-random-pool", FE16, FE16Options("random", 8, campaign_pool=("cindered-shadows", "crimson-flower"), seed=42)),
    ("fe16-dlc-dancer", FE16, FE16Options("azure-moon", 12, avatar_gender="female", randomize_classes=True,
        include_ashen_wolves=True, include_dlc_classes=True, include_dlc_anna=True,
        required_characters=("yuri", "hapi", "anna"), dancer_character_id="felix", seed=42)),
    ("fe16-partial-dlc", FE16, FE16Options("verdant-wind", 12, include_ashen_wolves=True,
        cindered_shadows_cleared_chapters=4, required_characters=("balthus", "constance"), seed=42)),
    ("fe17-story", FE17, FE17Options("story", 12, required_characters=("jean", "anna"), seed=42)),
    ("fe17-emblems", FE17, FE17Options("story", 12, randomize_emblems=True, seed=42)),
    ("fe17-small-team", FE17, FE17Options("story", 5, randomize_emblems=True, seed=42)),
    ("fe17-class-randomized", FE17, FE17Options("story", 12, randomize_classes=True, seed=42)),
    ("fe17-bracelets", FE17, FE17Options("story", 12, randomize_emblems=True, include_dlc_emblems=True,
        require_lords=True, lords_count_toward_size=False, seed=42)),
    ("fe17-xenologue", FE17, FE17Options("story", 16, randomize_classes=True, include_dlc_emblems=True,
        include_xenologue_recruits=True, include_xenologue_classes=True, xenologue_cleared_after_chapter=12,
        required_characters=("nel", "rafal", "zelestia", "gregory", "madeline"), seed=42)),
    ("fe18-cai", FE18, FE18Options("cai", 6, require_auto_recruits=True, require_lords=True, seed=42)),
    ("fe18-dietrich", FE18, FE18Options("dietrich", 6, require_lords=True, seed=42)),
    ("fe18-theodora", FE18, FE18Options("theodora", 6, randomize_classes=True, seed=42)),
    ("fe18-leda", FE18, FE18Options("leda", 7, require_auto_recruits=True, require_recruit_supports=True, seed=42)),
    ("fe18-salvation", FE18, FE18Options("salvation", 10, randomize_classes=True, include_limited_classes=True, seed=42)),
    ("fe18-random", FE18, FE18Options("random", 5, campaign_pool=("cai", "leda"), seed=42)),
    ("fe18-fresh", FE18, FE18Options("cai", 3, fresh_start=True, required_characters=("cai", "peter", "tialla"), seed=42)),
    ("fe9-free-prologue", FE9, DraftOptions("story", 10, excluded_characters=("ike",), seed=42)),
    ("fe10-free-1-9", FE10, DraftOptions("story", 15, excluded_characters=("micaiah",), seed=42)),
    ("fe11-retainers", FE11, DraftOptions("normal", 12, require_retainers=True, seed=42)),
    ("fe14-explicit-free-lord", FE14, FE14Options("birthright", 6, required_characters=("corrin",),
                                               lords_count_toward_size=False, seed=42)),
    ("fe17-retainers", FE17, FE17Options("story", 6, require_retainers=True, require_recruit_supports=True, seed=42)),
    ("fe18-retainers", FE18, FE18Options("cai", 6, require_retainers=True, require_recruit_supports=True, seed=42)),
)


def snapshot(game, options):
    result = draft(game, options)
    return {
        "options": asdict(options),
        "result": asdict(result),
        "summary": {
            "team_size": result.team_size,
            "drafted_names": [entry.name for entry in result.drafted],
            "free_names": [entry.name for entry in result.free],
            "character_ids": [character.id for character in result.characters],
            "covered_chapter_ids": [entry.chapter.id for entry in result.chapter_coverage if entry.covered],
            "required_route_ids": [route.id for route in result.routes if route.required],
            "tower_size": result.tower.size if result.tower else None,
        },
    }


def canonical_json(value):
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


class DraftSnapshotTests(unittest.TestCase):
    def test_expected_outputs(self):
        for name, game, options in CASES:
            with self.subTest(case=name):
                path = FIXTURE_DIR / f"{name}.json"
                expected = path.read_text(encoding="utf-8")
                actual = canonical_json(snapshot(game, options))
                self.assertEqual(expected, actual)

    def test_fixture_inventory(self):
        self.assertEqual(
            {path.stem for path in FIXTURE_DIR.glob("*.json")},
            {name for name, _, _ in CASES},
        )


def update_snapshots():
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    for name, game, options in CASES:
        path = FIXTURE_DIR / f"{name}.json"
        path.write_text(canonical_json(snapshot(game, options)), encoding="utf-8")
        print(f"Updated {path.name}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--update-snapshots"]:
        update_snapshots()
    else:
        unittest.main()
