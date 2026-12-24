"""Certification-based class catalog and target-first development paths."""

from dataclasses import dataclass
from typing import Tuple

from ...drafting.result import (ClassAssignment, SkillLearnsetEntry, SkillRank,
                                ThreeHousesCertification, ThreeHousesClassPath)
from ...models import CharacterClassProfile, UnitClass
from .data import CF, AM, VW, FEMALE, STARTING_CLASSES, CINDERED
from .skill_data import CINDERED_SKILLS, SKILL_DATA, SKILLS, UNIVERSAL_ARTS

RANKS = ("E", "E+", "D", "D+", "C", "C+", "B", "B+", "A", "A+", "S", "S+")
RANK_ORDER = {rank: n for n, rank in enumerate(RANKS)}
LEVELS = {"trainee": 0, "beginner": 5, "intermediate": 10, "advanced": 20, "master": 30, "dlc": 20, "unique": 0}
SEALS = {"beginner": "Beginner Seal", "intermediate": "Intermediate Seal", "advanced": "Advanced Seal",
         "master": "Master Seal", "dlc": "Abyssian Exam Pass"}


@dataclass(frozen=True)
class CertificationClass:
    id: str
    tier: str
    requirements: Tuple[Tuple[SkillRank, ...], ...] = ((),)
    gender: str = ""
    exclusive: Tuple[str, ...] = ()
    prerequisite: str = ""
    seal: str = ""
    unlock_chapter: int = 0
    magic_uses: str = "none"
    combat_arts: Tuple[str, ...] = ()
    class_spells: Tuple[str, ...] = ()
    adjutant: str = "attack"


def _class(id, tier, skills="", **kwargs):
    alternatives = tuple(tuple(SkillRank(*requirement.split(" ")) for requirement in option.split(",") if requirement)
                         for option in skills.split("|"))
    return CertificationClass(id, tier, alternatives, **kwargs)


CERTIFICATION_CLASSES = (
    _class("noble", "trainee", magic_uses="half"), _class("commoner", "trainee", magic_uses="half"),
    _class("myrmidon", "beginner", "sword D"), _class("soldier", "beginner", "lance D"),
    _class("fighter", "beginner", "axe D|bow D|brawling D"),
    _class("monk", "beginner", "reason D|faith D", magic_uses="half", adjutant="heal"),
    _class("lord", "intermediate", "sword D+,authority C", exclusive=("edelgard", "dimitri", "claude"), combat_arts=("Subdue",)),
    _class("mercenary", "intermediate", "sword C"), _class("thief", "intermediate", "sword C"),
    _class("armored-knight", "intermediate", "axe C,heavy-armor D", adjutant="guard"),
    _class("cavalier", "intermediate", "lance C,riding D"), _class("brigand", "intermediate", "axe C"),
    _class("archer", "intermediate", "bow C"), _class("brawler", "intermediate", "brawling C", gender="male", adjutant="guard"),
    _class("mage", "intermediate", "reason C", magic_uses="full", class_spells=("Fire",)),
    _class("dark-mage", "intermediate", "reason C", gender="male", seal="Dark Seal", magic_uses="full", class_spells=("Miasma Δ",)),
    _class("priest", "intermediate", "faith C", magic_uses="full", class_spells=("Heal",), adjutant="heal"),
    _class("pegasus-knight", "intermediate", "lance C,flying D", gender="female", combat_arts=("Triangle Attack",)),
    _class("hero", "advanced", "sword B,axe C", gender="male"),
    _class("swordmaster", "advanced", "sword A", combat_arts=("Astra",)),
    _class("assassin", "advanced", "sword B,bow C", combat_arts=("Assassinate",)),
    _class("fortress-knight", "advanced", "axe B,heavy-armor B", adjutant="guard"),
    _class("paladin", "advanced", "lance B,riding B"), _class("wyvern-rider", "advanced", "axe B,flying C"),
    _class("warrior", "advanced", "axe A"),
    _class("sniper", "advanced", "bow A", combat_arts=("Hunter's Volley",)),
    _class("grappler", "advanced", "brawling A", gender="male", combat_arts=("Fierce Iron Fist",), adjutant="guard"),
    _class("warlock", "advanced", "reason A", magic_uses="full"),
    _class("dark-bishop", "advanced", "reason A", gender="male", prerequisite="dark-mage", seal="Dark Seal", magic_uses="full", class_spells=("Miasma Δ",)),
    _class("bishop", "advanced", "faith A", magic_uses="full", adjutant="heal"),
    _class("falcon-knight", "master", "sword C,lance A,flying B+", gender="female"),
    _class("wyvern-lord", "master", "lance C,axe A,flying A"),
    _class("mortal-savant", "master", "sword A,reason B+", magic_uses="full"),
    _class("great-knight", "master", "axe B+,heavy-armor A,riding B+", adjutant="guard"),
    _class("bow-knight", "master", "lance C,bow A,riding A"),
    _class("dark-knight", "master", "lance C,reason B+,riding A", magic_uses="full"),
    _class("holy-knight", "master", "lance C,faith B+,riding A", magic_uses="full", adjutant="heal"),
    _class("war-master", "master", "axe A,brawling A", gender="male", combat_arts=("War Master's Strike",)),
    _class("gremory", "master", "reason A,faith A", gender="female", magic_uses="full"),
    _class("trickster", "dlc", "sword B,faith B", prerequisite="thief", magic_uses="half", combat_arts=("Foul Play",)),
    _class("war-monk", "dlc", "brawling B+,faith C+", gender="male", magic_uses="half", combat_arts=("Pneuma Gale",), class_spells=("Heal",), adjutant="guard"),
    _class("war-cleric", "dlc", "brawling B+,faith C+", gender="female", magic_uses="half", combat_arts=("Pneuma Gale",), class_spells=("Heal",), adjutant="guard"),
    _class("dark-flier", "dlc", "reason B+,flying C", gender="female", magic_uses="full"),
    _class("valkyrie", "dlc", "reason B,riding B", gender="female", magic_uses="full"),
    _class("enlightened-one", "unique", exclusive=("byleth",), unlock_chapter=11, magic_uses="full"),
    _class("armored-lord", "unique", exclusive=("edelgard",), unlock_chapter=13, adjutant="guard"),
    _class("emperor", "unique", exclusive=("edelgard",), unlock_chapter=16, combat_arts=("Flickering Flower",), adjutant="guard"),
    _class("high-lord", "unique", exclusive=("dimitri",), unlock_chapter=13),
    _class("great-lord", "unique", exclusive=("dimitri",), unlock_chapter=16, combat_arts=("Paraselene",)),
    _class("wyvern-master", "unique", exclusive=("claude",), unlock_chapter=13),
    _class("barbarossa", "unique", exclusive=("claude",), unlock_chapter=17, combat_arts=("Wind God",)),
    _class("death-knight", "unique", exclusive=("jeritza",), unlock_chapter=13, magic_uses="full"),
    _class("dancer", "unique", unlock_chapter=9, magic_uses="full", combat_arts=("Sword Dance",)),
)
CLASS_BY_ID = {row.id: row for row in CERTIFICATION_CLASSES}
CLASSES = tuple(UnitClass(row.id, row.id.replace("-", " ").title(), row.id, row.tier) for row in CERTIFICATION_CLASSES)
CLASS_PROFILES = tuple(CharacterClassProfile(unit, canon) for unit, canon in STARTING_CLASSES.items())

# Natural class tracks are selected after the final class, so a target with
# two routes is no more likely to be selected than one with a single route.
TRACKS = {
    "hero": (("myrmidon", "mercenary", "hero"), ("fighter", "brigand", "hero")),
    "swordmaster": (("myrmidon", "mercenary", "swordmaster"), ("myrmidon", "thief", "swordmaster")),
    "assassin": (("myrmidon", "thief", "assassin"), ("fighter", "archer", "assassin")),
    "fortress-knight": (("fighter", "armored-knight", "fortress-knight"),),
    "paladin": (("soldier", "cavalier", "paladin"),),
    "wyvern-rider": (("fighter", "brigand", "wyvern-rider"), ("soldier", "pegasus-knight", "wyvern-rider")),
    "warrior": (("fighter", "brigand", "warrior"),),
    "sniper": (("fighter", "archer", "sniper"),),
    "grappler": (("fighter", "brawler", "grappler"), ("fighter", "brigand", "grappler")),
    "warlock": (("monk", "mage", "warlock"),),
    "dark-bishop": (("monk", "dark-mage", "dark-bishop"),),
    "bishop": (("monk", "priest", "bishop"),),
    "falcon-knight": (("soldier", "pegasus-knight", "paladin", "falcon-knight"),
                      ("soldier", "pegasus-knight", "wyvern-rider", "falcon-knight")),
    "wyvern-lord": (("fighter", "brigand", "wyvern-rider", "wyvern-lord"),
                    ("soldier", "pegasus-knight", "wyvern-rider", "wyvern-lord")),
    "mortal-savant": (("myrmidon", "mercenary", "swordmaster", "mortal-savant"),
                      ("monk", "mage", "warlock", "mortal-savant")),
    "great-knight": (("fighter", "armored-knight", "fortress-knight", "great-knight"),
                     ("soldier", "cavalier", "paladin", "great-knight")),
    "bow-knight": (("fighter", "archer", "sniper", "bow-knight"),
                   ("soldier", "cavalier", "paladin", "bow-knight")),
    "dark-knight": (("monk", "mage", "warlock", "dark-knight"), ("soldier", "cavalier", "paladin", "dark-knight")),
    "holy-knight": (("monk", "priest", "bishop", "holy-knight"), ("soldier", "cavalier", "paladin", "holy-knight")),
    "war-master": (("fighter", "brawler", "grappler", "war-master"), ("fighter", "brigand", "warrior", "war-master")),
    "gremory": (("monk", "mage", "warlock", "gremory"), ("monk", "priest", "bishop", "gremory")),
    "trickster": (("myrmidon", "thief", "trickster"),),
    "war-monk": (("fighter", "brawler", "war-monk"), ("monk", "priest", "war-monk")),
    "war-cleric": (("fighter", "brigand", "war-cleric"), ("monk", "priest", "war-cleric")),
    "dark-flier": (("monk", "mage", "dark-flier"), ("soldier", "pegasus-knight", "dark-flier")),
    "valkyrie": (("monk", "mage", "valkyrie"), ("soldier", "cavalier", "valkyrie")),
    "enlightened-one": (("myrmidon", "mercenary", "enlightened-one"), ("monk", "priest", "enlightened-one")),
    "armored-lord": (("fighter", "lord", "armored-lord"),),
    "emperor": (("fighter", "lord", "armored-lord", "emperor"),),
    "high-lord": (("soldier", "lord", "high-lord"),),
    "great-lord": (("soldier", "lord", "high-lord", "great-lord"),),
    "wyvern-master": (("fighter", "archer", "sniper", "wyvern-master"),),
    "barbarossa": (("fighter", "archer", "sniper", "wyvern-master", "barbarossa"),),
    "death-knight": (("death-knight",),),
    "dancer": (("myrmidon", "dancer"), ("monk", "dancer")),
}

CANON_FINAL = {
    "byleth": "enlightened-one", "edelgard": "emperor", "hubert": "dark-bishop", "ferdinand": "paladin",
    "linhardt": "bishop", "caspar": "warrior", "bernadetta": "sniper", "dorothea": "warlock", "petra": "assassin",
    "dimitri": "great-lord", "dedue": "fortress-knight", "felix": "swordmaster", "ashe": "sniper", "sylvain": "paladin",
    "mercedes": "bishop", "annette": "warlock", "ingrid": "falcon-knight", "claude": "barbarossa", "lorenz": "dark-knight",
    "raphael": "grappler", "ignatz": "sniper", "lysithea": "gremory", "marianne": "bishop", "hilda": "warrior",
    "leonie": "bow-knight", "seteth": "wyvern-rider", "flayn": "bishop", "manuela": "bishop", "hanneman": "warlock",
    "catherine": "swordmaster", "shamir": "sniper", "alois": "warrior", "gilbert": "fortress-knight", "cyril": "wyvern-rider",
    "jeritza": "death-knight", "anna": "assassin", "yuri": "trickster", "balthus": "war-monk",
    "constance": "dark-flier", "hapi": "valkyrie",
}
DLC_FALLBACK = {"yuri": "assassin", "balthus": "grappler", "constance": "gremory", "hapi": "dark-knight"}
CANON_VARIANTS = {"leonie": 1, "lorenz": 1, "lysithea": 0, "ingrid": 0}

# The separate side story starts with these fixed certifications, irrespective
# of the skill ranks actually required in the main campaign.
CINDERED_CLASSES = {
    "byleth": ("swordmaster", "commoner", "mercenary", "priest"),
    "edelgard": ("fortress-knight", "noble", "lord", "warrior"),
    "dimitri": ("paladin", "noble", "lord", "hero"),
    "claude": ("wyvern-rider", "noble", "lord", "sniper"),
    "linhardt": ("bishop", "noble", "priest", "warlock"),
    "ashe": ("sniper", "commoner", "archer", "assassin"),
    "hilda": ("warrior", "noble", "brigand", "pegasus-knight"),
    "yuri": ("trickster", "commoner", "thief"), "balthus": ("war-monk", "noble"),
    "constance": ("dark-flier", "noble"), "hapi": ("valkyrie", "commoner"),
}


def _allowed(class_id, unit, gender, options):
    info = CLASS_BY_ID[class_id]
    return (not info.gender or gender == info.gender) and (not info.exclusive or unit in info.exclusive) and (
        info.tier != "dlc" or options.include_dlc_classes and options.cindered_shadows_cleared_chapters >= 1)


def _targets(requirements):
    best = {}
    for requirement in requirements:
        if RANK_ORDER[requirement.rank] > RANK_ORDER.get(best.get(requirement.skill, ""), -1):
            best[requirement.skill] = requirement.rank
    return tuple(SkillRank(skill, best[skill]) for skill in SKILLS if skill in best)


def _certifications(path):
    certifications = []
    for index, class_id in enumerate(path):
        later_targets = _targets(req for later in path[index + 1:] for req in CLASS_BY_ID[later].requirements[0])
        future = {rank.skill: RANK_ORDER[rank.rank] for rank in later_targets}
        info = CLASS_BY_ID[class_id]
        requirements = min(info.requirements, key=lambda option: sum(max(0, RANK_ORDER[rank.rank] - future.get(rank.skill, 0)) for rank in option))
        requirement = "Win the White Heron Cup with at least 13 Charm" if class_id == "dancer" else ""
        certifications.append(ThreeHousesCertification(class_id, LEVELS[info.tier], info.seal or SEALS.get(info.tier, ""),
                            requirements, info.prerequisite, info.unlock_chapter, "C" if info.tier == "master" else "", requirement))
    return tuple(certifications)


def class_path(unit, gender, options, rng, dancer, recruitment_class=None):
    actual_gender = gender if unit == "byleth" else "female" if unit in FEMALE else "male"
    initial, strengths, weaknesses, budding, reward, personal = SKILL_DATA[unit]
    fixed = ()
    starting = recruitment_class or STARTING_CLASSES[unit]
    if options.campaign == CINDERED:
        starting = CINDERED_CLASSES[unit][0]
        final = rng.choice(CINDERED_CLASSES[unit]) if options.randomize_classes else starting
        certs = ()
        fixed = tuple(SkillRank(skill, rank) for skill, rank in zip(SKILLS, CINDERED_SKILLS[unit]))
    else:
        legal = {goal: tuple(track for track in tracks if all(_allowed(step, unit, actual_gender, options) for step in track))
                 for goal, tracks in TRACKS.items() if goal != "dancer" and _allowed(goal, unit, actual_gender, options)}
        legal = {goal: tracks for goal, tracks in legal.items() if tracks}
        if unit == dancer:
            final = "dancer"
            track = rng.choice(TRACKS[final]) if options.randomize_classes else TRACKS[final][0]
        elif options.randomize_classes:
            final = rng.choice(sorted(legal))
            track = rng.choice(legal[final])
        else:
            final = CANON_FINAL[unit]
            if final not in legal:
                final = DLC_FALLBACK[unit]
            tracks = legal[final]
            track = tracks[min(CANON_VARIANTS.get(unit, 0), len(tracks) - 1)]
        if starting in track:
            track = track[track.index(starting) + 1:]
        certs = _certifications(track)
    targets = _targets(req for cert in certs for req in cert.requirements)
    learnset = tuple(SkillLearnsetEntry(*row, "combat-art") for row in UNIVERSAL_ARTS) + tuple(SkillLearnsetEntry(*row) for row in personal)
    if fixed:
        ranks = {rank.skill: RANK_ORDER[rank.rank] for rank in fixed}
        learnset = tuple(entry for entry in learnset if entry.rank in RANK_ORDER and RANK_ORDER[entry.rank] <= ranks[entry.skill])
    info = CLASS_BY_ID[final]
    details = ThreeHousesClassPath(unit, starting, final, certs, targets, strengths, weaknesses, budding, reward, learnset,
                                  info.magic_uses != "none", info.combat_arts, fixed,
                                  fixed or tuple(SkillRank(skill, rank) for skill, rank in zip(SKILLS, initial)),
                                  info.magic_uses, info.class_spells, info.adjutant)
    assignment = ClassAssignment(unit, starting, final, intermediate_class_ids=tuple(cert.class_id for cert in certs if cert.class_id != final))
    return assignment, details
