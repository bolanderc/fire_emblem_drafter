"""Native and optional recruitment, game maps and shared catalog."""

from types import SimpleNamespace

from ...drafting.result import EngageRecruitment
from ...models import Character, Chapter, Game, CharacterClassProfile, UnitClass
from .data import ROSTER, CLASS_DATA, STORY_MAPS, PARALOGUES
from .emblems import DIVINE_PARALOGUES
from .supports import catalog_supports, CATEGORIES

DLC_UNITS = frozenset(("nel", "rafal", "zelestia", "gregory", "madeline"))
ROSTER_BY_ID = {row[0]: row for row in ROSTER}
SPECIAL_RECRUITMENT = {
    "jean": "Talk with Alear during Budding Talent, or keep Jean alive until the end.",
    "anna": "Talk with Alear during Mysterious Merchant, or keep Anna alive until the end.",
    "jade": "Talk with Alear or Diamant, or keep Jade alive until the end.",
    "ivy": "Joins during Chapter 11 when Ivy's group arrives.",
    "kagetsu": "Joins during Chapter 11 when Ivy's group arrives.",
    "zelkov": "Joins during Chapter 11 when Ivy's group arrives.",
    "hortensia": "Automatically joins after Chapter 14.",
    "seadall": "Talk with Alear during Chapter 15.",
    "lindon": "Talk with Alear, Ivy or Hortensia during Chapter 18.",
    "saphir": "Talk with Alear, Diamant or Alcryst, or keep Saphir alive until the end.",
}
CLASSES = tuple(UnitClass(cid, name, cid, tier, branching_promotion_class_ids=promotions)
                for cid, name, tier, _, _, promotions in CLASS_DATA)
PROFILES = tuple(CharacterClassProfile(row[0], row[3]) for row in ROSTER)


def chapter_id(number):
    return f"story:{number}"


def paralogue_id(slug):
    return "story:paralogue:" + slug


def recruits_for(options):
    recruits = {}
    for unit, _, first, start, _, _, _, para in ROSTER:
        join = chapter_id(first)
        requirement = SPECIAL_RECRUITMENT.get(unit, "Automatic story recruitment.")
        if para:
            join = paralogue_id(para)
        elif unit in DLC_UNITS:
            if not options.include_xenologue_recruits:
                continue
            first = options.xenologue_cleared_after_chapter + 1
            join = chapter_id(first)
            requirement = f"Complete Fell Xenologue after Chapter {first - 1}."
        elif unit == "hortensia":
            first += 1
        recruits[unit] = EngageRecruitment(unit, join, first, requirement, start)
    return recruits


def preparation_chapter(recruit):
    unit = recruit.character_id
    if unit in DLC_UNITS or recruit.join_chapter_id.startswith("story:paralogue:") or unit == "hortensia":
        return recruit.first_story_chapter
    return recruit.first_story_chapter + 1


def story_chapters(recruits):
    return tuple(Chapter(chapter_id(n), str(n), name, "story",
                         available_character_ids=tuple(unit for unit, recruit in recruits.items() if recruit.first_story_chapter <= n))
                 for n, name in enumerate(STORY_MAPS))


def paralogue_chapter(slug, title, first, recruits):
    # The two recruitment maps can be played as soon as unlocked. Their
    # recruits can act on that map if the player performs the talk.
    available = tuple(unit for unit, recruit in recruits.items()
                      if preparation_chapter(recruit) <= first and
                      (recruit.join_chapter_id != paralogue_id(slug) or unit in ("jean", "anna")))
    return Chapter(paralogue_id(slug), f"{first}+", title, "story", optional=True,
                   available_character_ids=available)


def build_game():
    recruits = recruits_for(SimpleNamespace(include_xenologue_recruits=True, xenologue_cleared_after_chapter=6))
    chapters = story_chapters(recruits) + tuple(paralogue_chapter(slug, title, first, recruits)
                                               for slug, title, first, _ in PARALOGUES + DIVINE_PARALOGUES)
    supports = catalog_supports()
    partners = {unit: set() for unit in recruits}
    for support in supports:
        first, second = support.character_ids
        partners[first].add(second)
        partners[second].add(first)
    characters = tuple(Character(unit, name, CATEGORIES[unit], (recruits[unit].join_chapter_id,),
                                 tuple(sorted(partners[unit])), unit == "alear",
                                 recruitment_requirement=recruits[unit].requirement)
                       for unit, name, *_ in ROSTER)
    return Game("fe17", "Fire Emblem Engage", ("story",), characters, chapters, supports,
                support_campaigns=("story",), classes=CLASSES, class_profiles=PROFILES)


FE17 = build_game()
