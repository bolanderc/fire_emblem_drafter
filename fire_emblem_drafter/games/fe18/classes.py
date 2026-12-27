"""Class development paths and shared certification allocation."""

from .game import CHARACTERS, CLASSES_BY_ID
from .data import QUESTS
from .skill_data import PERSONAL
from .budget import DIVINE_ITEMS, LICENSES, renown_points
from ...drafting.result import FortuneClassPath, FortuneClassStep, SkillRank, SkillLearnsetEntry

TIERS = ("base", "beginner", "specialty", "advanced", "master", "divine")
SPECIAL = {"caladrius": ("cai", 7), "dragoon": ("cai", 8), "troubadour": ("cai", 10),
           "guardian": ("dietrich", 6), "ranger": ("dietrich", 10), "blacksmith": ("dietrich", 10),
           "cataphract": ("theodora", 8)}
CANON = {"gladiator": "warrior", "hunter": "sniper", "soldier": "dreadnought",
         "ornius-rider": "caladrius", "diviner": "ovate", "rogue": "ranger",
         "archer": "sniper", "wing-soldier": "dragoon", "light-cavalry": "bardinger",
         "charioteer": "forest-knight", "commoner": "warrior", "noble": "guardian",
         "cai": "bardinger", "dietrich": "shido", "leda": "ranger", "theodora": "guardian"}
ROUTE_QUESTS = {
    ("cai", "caladrius"): ("q-121",), ("cai", "dragoon"): ("q-125",),
    ("cai", "troubadour"): ("q-123",),
    ("dietrich", "guardian"): tuple(f"q-{n}" for n in range(126, 131)),
    ("dietrich", "ranger"): tuple(f"q-{n}" for n in range(126, 135)),
    ("theodora", "cataphract"): tuple(f"q-{n}" for n in range(135, 143)),
    ("theodora", "guardian"): tuple(f"q-{n}" for n in range(135, 145)),
    ("theodora", "dragoon"): tuple(f"q-{n}" for n in range(135, 149)),
    ("leda", "ranger"): ("q-170", "q-149", "q-171", "q-172", "q-173", "q-167", "q-174"),
    ("leda", "troubadour"): ("q-170", "q-149", "q-171", "q-172", "q-173", "q-167", "q-174"),
}
MASTER_QUESTS = {"valkyrium": "q-084", "swordmaster": "q-085", "high-savant": "q-086",
                 "great-knight": "q-087", "bow-knight": "q-088", "war-monk": "q-089"}
RANKS = ("E", "E+", "D", "D+", "C", "C+", "B", "B+", "A", "A+", "S", "S+")


def legal_classes(unit, recruit, route, options, gender):
    if unit in ("klapka", "tahonia"):
        yield CHARACTERS[unit][2]
        return
    for row in CLASSES_BY_ID.values():
        cid, _, tier, *_ = row
        if unit in ('orchel', 'goliath') and ('Cavalry' in row[3] or 'Flying' in row[3]):
            continue
        if cid in ("wing-soldier", "celestial-trooper") and gender != "f":
            continue
        if cid == "dancer" and (not options.include_limited_classes or route not in ("leda", "salvation")):
            continue
        if tier == "divine" and (route != "salvation" or not options.include_limited_classes):
            continue
        if route != "salvation" and (tier == "master" or cid == "elephant-rider"):
            continue
        if options.fresh_start and route != "salvation" and cid in SPECIAL:
            unlock_route, _ = SPECIAL[cid]
            if route != unlock_route and (route, cid) not in {
                ("theodora", "guardian"), ("theodora", "dragoon"), ("leda", "ranger"), ("leda", "troubadour")
            }:
                continue
        yield cid


def path_for(unit, recruit, initial, final, route, options, rng, ledger, join, used):
    strengths, weaknesses, learnset = PERSONAL.get(unit, ((), (), ()))
    row = CLASSES_BY_ID[final]
    start_tier = TIERS.index(CLASSES_BY_ID[initial][2])
    end_tier = TIERS.index(row[2])
    steps = []
    targets = {}
    if initial != final:
        tiers = range(start_tier + 1, end_tier + 1) if end_tier > start_tier else (end_tier,)
        for position in tiers:
            tier = TIERS[position]
            if position == end_tier:
                cid = final
            else:
                potential = [key for key in legal_classes(unit, recruit, route, options,
                             options.avatar_gender if unit == "eshmel" else CHARACTERS[unit][1])
                             if CLASSES_BY_ID[key][2] == tier and key != "dancer" and key not in DIVINE_ITEMS]
                if not potential:
                    return None
                def score(key):
                    return len(set(CLASSES_BY_ID[key][6]) & set(row[6]) & set(strengths))
                best = max(map(score, potential))
                cid = rng.choice([key for key in potential if score(key) == best])
            info = CLASSES_BY_ID[cid]
            reqs = max(info[5], key=lambda req: sum(skill in strengths for skill, _ in req))
            for skill, rank in reqs:
                if skill not in targets or RANKS.index(rank) > RANKS.index(targets[skill]):
                    targets[skill] = rank
            required = ()
            cost, earliest = LICENSES.get(tier, (0, 1))
            item = tier + "-license" if tier in LICENSES else ""
            if route == "salvation":
                earliest = 2 if tier != "divine" else 4
            elif tier == "beginner" and route != "theodora":
                earliest = max(5, earliest)
            if options.fresh_start and route != "salvation" and cid in SPECIAL:
                required = ROUTE_QUESTS.get((route, cid), ())
                if cid == "blacksmith":
                    if not ledger.acquire("magic-echo-shard", 200, max(join, earliest), unit):
                        return None
                    if not ledger.action(max(join, earliest), "Upgrade ten D-rank combat arts",
                                         items=(("magic-echo-shard", -200),),
                                         conditional="Confirm ten available D-rank combat arts and upgrade them at Smyrnos's Temple."):
                        return None
                if route == "leda":
                    earliest = max(earliest, 11)
            if cid == "dancer":
                item, cost = "dancer-s-necklace", 0
                required = ("q-043",) if route == "leda" else ()
                earliest = 9 if route == "leda" else 2
            elif cid in DIVINE_ITEMS:
                item, cost, earliest = DIVINE_ITEMS[cid], 0, 4
            elif cid in MASTER_QUESTS:
                required = ("q-079", "q-089") if cid == "war-monk" else (MASTER_QUESTS[cid],)
            elif cid == "elephant-rider":
                required = ("q-083",)
                item, cost, earliest = "elephant-license", 1500, 2
            last = 6 if route == "salvation" else 12
            chapter = max(join, earliest)
            if route != "salvation":
                threshold = renown_points({"specialty": 4, "advanced": 8}.get(tier, 1))
                while chapter <= last and ledger.renown_at(chapter) < threshold:
                    chapter += 1
            if chapter > last:
                return None
            if required:
                for quest in required:
                    if quest not in ledger.completed_at:
                        window = QUESTS[quest][2].get(route)
                        first = window[0] if window and window[0] is not None else chapter
                        if not any(ledger.quest(quest, when) for when in range(first, last + 1)):
                            return None
                    chapter = max(chapter, ledger.completed_at[quest])
                    if chapter > last:
                        return None
            if cid in DIVINE_ITEMS:
                if "diadem-keys" not in ledger.completed_at:
                    for when in range(chapter, last + 1):
                        if ledger.action(when, "Recover five Keys of the Diadem and unlock the temple",
                                         location="Heretics' Cave; Sand-Shadow Fort; Cougar Woodlands; Giant's-Print Fort; Enno Isle; Temple of the Diadem",
                                         turns=20, conditional="Confirm all five dungeon chest keys and travel to the Temple of the Diadem."):
                            ledger.complete("diadem-keys", when)
                            break
                    else:
                        return None
                chapter = max(chapter, ledger.completed_at["diadem-keys"])
            if item:
                if not ledger.acquire(item, 1, chapter, unit, conditional=cid == "dancer" or cid in DIVINE_ITEMS):
                    # Ordinary advanced licenses are available at a finite shop
                    # across chapters; postpone until stock is replenished.
                    for later in range(chapter + 1, last + 1):
                        if ledger.acquire(item, 1, later, unit, conditional=False):
                            chapter = later
                            break
                    else:
                        return None
                if not ledger.action(chapter, f"Certify {cid}", (unit,), items=((item, -1),)):
                    return None
            steps.append(FortuneClassStep(cid, info[4], tuple(SkillRank(*pair) for pair in reqs),
                                          item, earliest, chapter, cost, required))
            join = chapter
    return FortuneClassPath(unit, initial, final, row[3] if row[3] != "â€”" else "Infantry", row[7], tuple(steps),
                            tuple(SkillRank(k, v) for k, v in sorted(targets.items())), strengths, weaknesses,
                            tuple(SkillLearnsetEntry(*entry) for entry in learnset), row[6], recruit.source_campaigns)


def plan_classes(route, recruits, selected, planned, options, rng, ledger, gender):
    from copy import deepcopy
    paths = []
    used = set()
    order = sorted(selected)
    if options.randomize_classes:
        rng.shuffle(order)
    for unit in order:
        recruit = recruits[unit]
        initial = rng.choice(recruit.source_classes) if recruit.source_classes else CHARACTERS[unit][2]
        sex = gender if unit == "eshmel" else CHARACTERS[unit][1]
        choices = list(legal_classes(unit, recruit, route, options, sex))
        choices = [cid for cid in choices if cid not in used]
        if options.randomize_classes:
            rng.shuffle(choices)
            # Prefer endgame certifications, falling back to earlier legal tiers
            # when shared license stock, arrival dates or gold prevent them.
            choices.sort(key=lambda cid: min(4, TIERS.index(CLASSES_BY_ID[cid][2])), reverse=True)
        else:
            preferred = CANON.get(unit, CANON.get(initial, initial))
            choices = [cid for cid in (preferred, initial) if cid in choices]
        if initial not in used:
            choices.append(initial)
        for final in dict.fromkeys(choices):
            trial = deepcopy(ledger)
            path = path_for(unit, recruit, initial, final, route, options, rng, trial, planned[unit][0], used)
            if path and (final not in used):
                ledger = trial
                paths.append(path)
                if final == "dancer" or final in DIVINE_ITEMS:
                    used.add(final)
                break
        else:
            return None
    return tuple(sorted(paths, key=lambda path: path.character_id)), ledger
