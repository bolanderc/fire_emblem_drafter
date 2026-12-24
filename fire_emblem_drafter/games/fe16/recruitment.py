"""Fresh-playthrough recruitment windows and map availability."""

from ...drafting.result import RecruitmentThreshold, ThreeHousesRecruitment
from .data import (AM, CF, SS, VW, CINDERED, CINDERED_INITIAL, CINDERED_ROSTER, EXCLUSIVE, FACULTY,
                   HOUSE_BY_UNIT, HOUSE_LEADERS, HOUSES, STARTING_CLASSES, AUTO_CLASSES, STUDENT_RECRUITMENT, WOLVES)
from .support_data import SUPPORT_DATA


DISCOUNTS = {
    "D": ("D", "D", "D", "E+", "E+"), "C": ("C", "C", "D+", "D", "E+"),
    "B": ("B", "C+", "C", "D+", "D"), "B+": ("B+", "B", "C+", "D+", "D+"),
}
SUPPORT_LEVELS = ("none", "C", "C+", "B", "B+")
BYLETH_RANKS = {next(unit for unit in pair if unit != "byleth"): ranks for pair, ranks, _ in SUPPORT_DATA if "byleth" in pair}


def _thresholds(unit, campaign, earliest, latest, value, rank="", auto_offer=False, max_support=4):
    skills = DISCOUNTS[rank] if rank else ("",) * len(SUPPORT_LEVELS)
    gates = {level: (start, end) for level, windows, _ in BYLETH_RANKS.get(unit, ())
             for route, start, end in windows if route == campaign}
    thresholds = []
    # Conversations may be unlocked before the character becomes recruitable.
    first_support = 1
    for i, support in enumerate(SUPPORT_LEVELS[:max_support + 1]):
        if i:
            gate = gates.get(support) or (gates.get(support[0]) if support.endswith("+") else None)
            if gate is None:
                break
            first_support = max(first_support, gate[0])
            if first_support > min(gate[1], latest):
                break
        thresholds.append(RecruitmentThreshold(support, value * (5 - i) // 5, skills[i], auto_offer and i >= 3,
                                               max(earliest, first_support), latest))
    return tuple(thresholds)


def _class_windows(unit, earliest, latest, automatic):
    from .classes import CINDERED_CLASSES
    if automatic == "cindered":
        return ((earliest, latest, CINDERED_CLASSES[unit][0]),)
    if unit not in AUTO_CLASSES or automatic == "house":
        return ((earliest, latest, STARTING_CLASSES[unit]),)
    beginner, intermediate = AUTO_CLASSES[unit]
    return tuple((max(start, earliest), min(end, latest), class_id)
                 for start, end, class_id in ((1, 2, STARTING_CLASSES[unit]), (3, 5, beginner), (6, 22, intermediate))
                 if max(start, earliest) <= min(end, latest))


def recruitment(unit, campaign, gender):
    if campaign == CINDERED:
        if unit not in CINDERED_ROSTER:
            return None
        earliest = 1 if unit in CINDERED_INITIAL else 2
        return ThreeHousesRecruitment(unit, earliest, earliest, "automatic", recruitment_classes=_class_windows(unit, earliest, earliest, "cindered"))
    if unit in EXCLUSIVE and campaign not in EXCLUSIVE[unit]:
        return None
    leader = HOUSE_LEADERS[campaign]
    method, requirements, stat, skill_id, thresholds, alternate, rejoin = "automatic", (), "", "", (), None, None
    if unit == "byleth":
        earliest = latest = 0
    elif HOUSE_BY_UNIT.get(unit) == leader:
        earliest = latest = 1
        method = "house"
        if unit == "dedue":
            requirements = ("Complete War for the Weak before Chapter 12; Dedue returns as a reinforcement in Chapter 16",)
            rejoin = 16
    elif unit in STUDENT_RECRUITMENT:
        earliest, latest = (12, 12) if unit == "hilda" and campaign == SS else (2, 11 if campaign == CF else 12)
        if unit == "sylvain" and gender == "female":
            method = "talk"
            requirements = ("Female Byleth can recruit Sylvain without stat or skill requirements",)
        else:
            stat, value, skill_id, rank = STUDENT_RECRUITMENT[unit]
            method = "student"
            # Ferdinand and Caspar cannot reach B support during the academy.
            max_support = 2 if unit in ("ferdinand", "caspar") else 4
            thresholds = _thresholds(unit, campaign, earliest, latest, value, rank, max_support >= 3, max_support)
            if unit == "hilda" and campaign == SS:
                requirements = ("Hilda can be recruited only in Chapter 12; meals can build support before the route split, but gifts and lost items are unavailable until then",)
        if unit == "ashe" and campaign in (SS, VW):
            rejoin, requirements = 15, ("Recruit in Part I, defeat and persuade Ashe in Chapter 15; usable from Chapter 16",)
        if unit == "lorenz" and campaign in (SS, AM):
            rejoin, requirements = 16, ("Recruit in Part I, defeat and persuade Lorenz in Chapter 16; usable from Chapter 17",)
        if unit == "lysithea" and campaign == CF:
            alternate = 14
            requirements = ("Alternatively defeat and spare Lysithea in Chapter 14; usable from Chapter 15",)
    elif unit in WOLVES:
        earliest, latest, method = 2, 11 if campaign == CF else 12, "dlc"
        requirements = (f"Clear Cindered Shadows Chapter {WOLVES[unit]} and recruit in Abyss during Part I",)
    elif unit == "anna":
        earliest, latest, method = 3, {CF: 17, SS: 21, AM: 21, VW: 22}[campaign], "dlc"
        requirements = ("Own Anna DLC and recruit her in the monastery",)
    elif unit == "seteth":
        earliest = latest = 12
    elif unit == "flayn":
        earliest = latest = 7
    elif unit in ("gilbert", "jeritza"):
        earliest = latest = 13
        if unit == "gilbert":
            requirements = ("Arrives during Hunting by Daybreak",)
    elif campaign == SS and unit in ("catherine", "cyril", "shamir"):
        earliest = latest = 12
        # Shamir is also available for ordinary recruitment before the split.
        if unit == "shamir":
            earliest, method, stat = 6, "faculty", "level"
            thresholds = _thresholds(unit, campaign, earliest, latest, 15)
            requirements = ("Automatically joins in Chapter 12 if not recruited earlier",)
    elif unit in FACULTY:
        earliest, value = FACULTY[unit]
        latest, method, stat = (11 if campaign == CF or unit == "alois" else 12), "faculty", "level"
        thresholds = _thresholds(unit, campaign, earliest, latest, value)
    else:
        return None
    return ThreeHousesRecruitment(unit, earliest, latest, method, stat, skill_id, thresholds, requirements, alternate,
                                  rejoin, _class_windows(unit, earliest, latest, method))


def enabled_recruits(campaign, gender, options, unit_ids):
    recruits = {}
    for unit in unit_ids:
        if campaign != CINDERED:
            if unit in WOLVES and (not options.include_ashen_wolves or options.cindered_shadows_cleared_chapters < WOLVES[unit]):
                continue
            if unit == "anna" and not options.include_dlc_anna:
                continue
        data = recruitment(unit, campaign, gender)
        if data is not None:
            recruits[unit] = data
    return recruits


def available(unit, data, campaign, chapter):
    if campaign == CINDERED:
        return chapter >= data.earliest_chapter
    if chapter == 0:
        return unit == "byleth" or unit == HOUSE_LEADERS[campaign]
    if chapter < data.earliest_chapter:
        return False
    if chapter == 6 and unit == HOUSE_LEADERS[campaign]:
        return False
    if chapter == 11 and campaign in (CF, SS) and unit in ("edelgard", "hubert"):
        return False
    if data.return_chapter and 13 <= chapter <= data.return_chapter:
        if unit != "dedue" or chapter != data.return_chapter:
            return False
    if chapter == 13 and campaign != CF:
        # Only the original house, Byleth and the route-specific reinforcements
        # can participate in Hunting by Daybreak. Later arrivals count.
        return unit in HOUSES[HOUSE_LEADERS[campaign]] or unit == "byleth" or (
            campaign == SS and unit == "seteth" or campaign == AM and unit == "gilbert")
    return True
