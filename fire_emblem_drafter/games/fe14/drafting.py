"""Generate and validate legal Fates drafts."""

import itertools
import random
from dataclasses import replace
from functools import lru_cache

from ...drafting.engine import _slot_ids
from ...drafting.contract import family_supports_feasible, map_required
from ...drafting.result import (
    ChapterCoverage, ChildParentChoices, ClassAssignment, DraftEntry, DraftResult,
    FatesClassChoice, FatesClassRequirements, FatesDetails, MarriageValidation,
    PairUpClassBonus, ParentChoice, RouteResult,
)
from .chapters import CASTLE_RECRUITS, DLC_CLASS_MAP, available_maps, chapter_id, guests
from .avatar import avatar_increments, select_traits
from .class_access import ClassAccess
from .classes import PROMOTIONS, TALENTS, canon_class, extra_classes
from .data import CHILDREN, RECRUITMENT, ROYALS
from .game import SHURA
from .relationships import FamilySolver, RelationshipChoice, female
from .supports import CLASS_GUARD, support_pool


def _pairs(values):
    values = tuple(values)
    if any(not isinstance(members, (tuple, list)) or len(members) != 2
           or any(not isinstance(unit, str) for unit in members) for members in values):
        raise ValueError("Relationships must contain pairs of character IDs")
    return tuple(tuple(members) for members in values)


def _available(campaign, anna, shura):
    available = set(RECRUITMENT[campaign])
    if not anna:
        available.discard("anna")
    if shura == "kill":
        available.discard("shura")
    return available


def _lords(options, available):
    if options.lord_scope == "corrin":
        return {"corrin"}
    if options.lord_scope == "protagonists":
        return {"corrin", "azura"}
    return set(ROYALS & available)


def _choose_roster(options, gender, available, eligible, required, size, rng):
    if len(required) > size or size > len(eligible):
        return None
    if not required <= eligible or len(required) > size:
        return None
    adults = eligible - CHILDREN
    optional_children = sorted(eligible & CHILDREN - required)
    mandatory_children = required & CHILDREN
    preferred = required | set(rng.sample(sorted(eligible - required), size - len(required)))
    preferred_children = preferred & CHILDREN
    # Try the seeded preferred roster first and then vary its child subset.
    # The solver selects necessary parents before filling spare slots.
    preferred_optional = sorted(preferred_children - mandatory_children)
    other_children = sorted(set(optional_children) - preferred_children)
    rng.shuffle(preferred_optional)
    rng.shuffle(other_children)
    for distance in range(len(optional_children) + 1):
        for removed_count in range(min(distance, len(preferred_optional)) + 1):
            added_count = distance - removed_count
            count = len(preferred_children) - removed_count + added_count
            if added_count > len(other_children) or count + len(required - CHILDREN) > size:
                continue
            if len(adults) + count < size:
                continue
            for removed in itertools.combinations(preferred_optional, removed_count):
                for added in itertools.combinations(other_children, added_count):
                    children = (preferred_children - set(removed)) | set(added)
                    pool = adults | children
                    solver = FamilySolver(options.campaign, gender, available, required | children,
                                          pool, size, options.parent_draft_policy)
                    witness = solver.solve(options.required_marriages, options.required_friendships)
                    if witness:
                        selected = set(witness.roster)
                        selected.update(rng.sample(sorted(pool - selected), size - len(selected)))
                        return selected
    return None


def _query(solver, required_marriages, required_friendships, rules):
    @lru_cache(maxsize=None)
    def query(extra=(), friendships=(), recruit=(), forbidden=()):
        return solver.solve(required_marriages + extra, required_friendships + friendships,
                            tuple(rules), recruit, forbidden=forbidden)
    return query


def _random_classes(options, gender, access, solver, selected, rng):
    rules = []
    paths = {}
    used = {}
    if not options.randomize_classes:
        return paths, rules
    for unit in sorted(selected):
        available_paths = access.paths(unit)
        order = sorted(available_paths)
        rng.shuffle(order)
        caps = extra_classes(female(unit, gender), options.owned_campaign_count, options.include_dlc_classes)
        for path in order:
            if path[0] in caps and used.get(path[0], 0) >= caps[path[0]]:
                continue
            alternatives = available_paths[path]
            if solver.solve(options.required_marriages, options.required_friendships,
                            tuple(rules) + (alternatives,)):
                paths[unit] = path
                rules.append(alternatives)
                used[path[0]] = used.get(path[0], 0) + 1
                break
        else:
            raise ValueError("No legal class assignment for " + unit)
    return paths, rules


def _parent_choices(child, options, gender, access, query):
    choices = []
    for parents in access.solver.candidates(child):
        if query((parents,), recruit=(child,)) is None:
            continue
        variants = [(families, marriages) for families, marriages in access.variants(child)
                    if parents in marriages and query(marriages, recruit=(child,)) is not None]
        grandparents = tuple(sorted({marriage for _, marriages in variants for marriage in marriages
                                     if marriage != parents}))
        classes = tuple(sorted({family for families, _ in variants for family in families}))
        maps = tuple(sorted(chapter_id(options.campaign, RECRUITMENT[options.campaign][unit])
                            for unit in parents if unit in CHILDREN or unit in ("mozu", "anna")))
        choices.append(ParentChoice(parents, canon_class(child, female(child, gender)),
                                    classes, maps, grandparents))
    return tuple(choices)


def _validate_options(options):
    if options.avatar_gender not in ("male", "female", "random"):
        raise ValueError("Avatar gender must be male, female or random")
    if options.avatar_talent != "random" and options.avatar_talent not in TALENTS:
        raise ValueError("Unknown Corrin talent")
    if options.lord_scope not in ("corrin", "protagonists", "royals"):
        raise ValueError("Lord scope must be corrin, protagonists or royals")
    if options.parent_draft_policy not in ("any", "fixed", "both"):
        raise ValueError("Parent draft policy must be any, fixed or both")
    if type(options.owned_campaign_count) is not int or not 1 <= options.owned_campaign_count <= 3:
        raise ValueError("Owned campaign count must be 1, 2 or 3")
    if options.route_choices and (options.campaign != "conquest"
                                  or set(options.route_choices) != {"shura"}
                                  or options.route_choices["shura"] not in ("spare", "kill")):
        raise ValueError("Unknown or inapplicable Fates route choice")
    return replace(options, required_marriages=_pairs(options.required_marriages),
                   required_friendships=_pairs(options.required_friendships))


def draft_fates(game, options, explicit_required=()):
    options = _validate_options(options)
    boon, bane = select_traits(options.avatar_boon, options.avatar_bane, options.seed)
    campaign = options.campaign
    shura = options.route_choices.get("shura", "")
    available = _available(campaign, options.include_dlc_anna, shura)
    required = _slot_ids(game, options.required_characters)
    excluded = _slot_ids(game, options.excluded_characters)
    lords = _lords(options, available)
    if options.require_lords:
        required.update(lords)
    eligible = available - excluded
    if campaign == "revelation":
        eligible.discard("scarlet")
    if not options.include_children:
        eligible -= CHILDREN
    if required & excluded or not required <= eligible:
        raise ValueError("A required character is unavailable with these Fates options")
    free = (required if options.require_lords else _slot_ids(game, explicit_required)) & lords if not options.lords_count_toward_size else set()
    size = options.team_size + len(free)
    rng = random.Random(options.seed)
    genders = ["male", "female"] if options.avatar_gender == "random" else [options.avatar_gender]
    rng.shuffle(genders)
    for gender in genders:
        preliminary = FamilySolver(campaign, gender, available, required, eligible, size,
                                   options.parent_draft_policy)
        if preliminary.solve(options.required_marriages, options.required_friendships) is None:
            continue
        selected = _choose_roster(options, gender, available, eligible, required, size, rng)
        if selected is not None:
            break
    else:
        raise ValueError("No legal Fates draft satisfies team, relationships and chapter coverage")
    talent = rng.choice(TALENTS) if options.avatar_talent == "random" else options.avatar_talent
    solver = FamilySolver(campaign, gender, available, selected, selected, size, options.parent_draft_policy)
    access = ClassAccess(solver, talent, selected, options.include_partner_seals,
                         options.include_friendship_seals, options.owned_campaign_count, options.include_dlc_classes)
    paths, rules = _random_classes(options, gender, access, solver, selected, rng)
    query = _query(solver, options.required_marriages, options.required_friendships, rules)

    choices = {child: _parent_choices(child, options, gender, access, query)
               for child in sorted(selected & CHILDREN)}
    assignments = []
    class_requirements = []
    class_ids = set()
    dlc_maps = {"dlc-anna"} if options.include_dlc_anna else set()
    for unit in sorted(selected):
        canon = canon_class(unit, female(unit, gender))
        promotions = PROMOTIONS.get(canon, ())
        if canon == "nohr-prince" and campaign != "revelation":
            promotions = ("hoshido-noble" if campaign == "birthright" else "nohr-noble",)
        assigned, promotion = paths.get(unit, (canon, promotions[0] if len(promotions) == 1 else ""))
        assignments.append(ClassAssignment(unit, canon, assigned, promotion))
        class_ids.update({canon, assigned, promotion} - {""})
        if unit in paths:
            alternatives = tuple(FatesClassChoice(choice.marriages, choice.friendships)
                                 for choice in access.paths(unit)[paths[unit]]
                                 if query(choice.marriages, choice.friendships) is not None)
            class_requirements.append(FatesClassRequirements(unit, alternatives))
        if assigned in DLC_CLASS_MAP and options.include_dlc_classes:
            owned_bonus = (assigned == "dread-fighter" and options.owned_campaign_count >= 2
                           or assigned == "dark-falcon" and options.owned_campaign_count == 3)
            if not owned_bonus or sum(item.assigned_class_id == assigned for item in assignments) > 2:
                dlc_maps.add(DLC_CLASS_MAP[assigned])

    witnesses = {query()}
    for child in sorted(CHILDREN & available):
        witness = query(recruit=(child,))
        if witness:
            witnesses.add(witness)
    for child, parent_options in choices.items():
        witnesses.update(query((choice.parent_ids,), recruit=(child,))
                         for choice in parent_options)
    def needs(unit):
        if unit in selected:
            return True
        without = FamilySolver(campaign, gender, available - {unit}, selected, selected, size,
                               options.parent_draft_policy)
        return without.solve(options.required_marriages, options.required_friendships, tuple(rules)) is None

    requirements = {unit: CASTLE_RECRUITS[unit] for unit in selected if unit in CASTLE_RECRUITS}
    if campaign == "birthright" and needs("kaze"):
        requirements["kaze"] = "Reach A or S support with Corrin before the end of Chapter 15"
    if campaign == "conquest" and needs("shura"):
        requirements["shura"] = "Spare Shura after Chapter 16"
    if campaign == "revelation" and needs("scarlet"):
        requirements["scarlet"] = "Complete the marriage before Chapter 18"
    compatible = {}
    schedules = []
    for witness in witnesses:
        keep_kaze = ("kaze" in selected or any("kaze" in marriage for marriage in witness.marriages)
                     or any("kaze" in friendship for friendship in witness.friendships))
        report_dlc = dlc_maps | (set(DLC_CLASS_MAP.values()) if options.include_dlc_classes else set())
        schedule = available_maps(campaign, gender, available, witness, report_dlc, keep_kaze)
        schedules.append(schedule)
        for number, units in schedule.items():
            compatible.setdefault(number, set()).update(units)
    reports = tuple(ChapterCoverage(
        replace(chapter, available_character_ids=tuple(sorted(compatible[chapter.number] - (
            {"scarlet"} if campaign == "revelation" else set()))),
                free_guest_character_ids=guests(campaign, chapter.number) + (
                    ("scarlet",) if campaign == "revelation" and "scarlet" in compatible[chapter.number] else ())),
        tuple(sorted(selected & compatible[chapter.number])),
    ) for chapter in game.chapters if chapter.campaign == campaign and chapter.number in compatible)
    required_maps = {RECRUITMENT[campaign][unit] for unit in selected
                     if unit in CHILDREN or unit in ("mozu", "anna")}
    required_maps.update(dlc_maps - ({"dlc-anna"} if "anna" not in selected else set()))
    for unit in sorted(available - selected):
        if unit not in CHILDREN and unit not in ("mozu", "anna"):
            continue
        if needs(unit):
            required_maps.add(RECRUITMENT[campaign][unit])
    reports += tuple(ChapterCoverage(chapter, ()) for chapter in game.chapters
                     if chapter.campaign == campaign and (chapter.number in required_maps or options.include_dlc_classes and chapter.number in ("dlc-royal-royale", "dlc-grandmaster"))
                     and chapter.id not in {row.chapter.id for row in reports})
    required_ids = {chapter.id for chapter in game.chapters if chapter.campaign == campaign and chapter.number in required_maps}
    coverage = any(all(selected & schedule.get(chapter.number, set()) for chapter in game.chapters
                       if chapter.campaign == campaign and map_required(game.id, chapter, options, required_ids)
                       and (chapter.number in schedule or chapter.id in required_ids))
                   for schedule in schedules)
    routes = ()
    if campaign == "conquest":
        compatible_choices = tuple(choice for choice in SHURA.choices
                                   if (not shura or shura == choice.id)
                                   and (choice.id != "kill" or "shura" not in requirements))
        routes = (RouteResult(SHURA.id, SHURA.name, compatible_choices),)
    supports = support_pool(campaign, gender, selected, choices, access, query, avatar_increments(boon, bane))
    details = FatesDetails(
        gender, talent, options.parent_draft_policy, options.required_marriages, options.required_friendships,
        tuple(ChildParentChoices(child, choices[child]) for child in sorted(choices)),
        tuple(class_requirements),
        tuple(PairUpClassBonus(unit, tuple(CLASS_GUARD[unit])) for unit in sorted(class_ids)),
        tuple(sorted(requirements.items())), options.include_dlc_anna, tuple(sorted(excluded)),
        options.include_children, options.owned_campaign_count, options.include_dlc_classes,
        options.include_partner_seals, options.include_friendship_seals, shura,
        avatar_boon=boon, avatar_bane=bane,
    )
    entries = tuple(DraftEntry(character.id, (character,)) for character in game.characters if character.id in selected)
    chapter_reports = {report.chapter.id: report.chapter for report in reports}
    return DraftResult(game.id, campaign, False, tuple(entry for entry in entries if entry.id not in free),
                       tuple(entry for entry in entries if entry.id in free), supports, routes,
                       tuple(chapter_reports.get(chapter.id, chapter) for chapter in game.chapters if chapter.campaign == campaign
                             and chapter.number in required_maps),
                       reports, coverage_feasible=coverage, class_assignments=tuple(assignments), fates=details)


def validate_fates_relationships(result, marriages=(), friendships=(), *, complete=True):
    """Check a complete relationship plan, or whether a partial plan can be extended."""
    if result.game_id != "fe14" or result.fates is None:
        raise ValueError("Relationship validation requires a Fates draft")
    try:
        marriages, friendships = _pairs(marriages), _pairs(friendships)
    except (TypeError, ValueError) as error:
        return MarriageValidation(False, str(error))
    details = result.fates
    selected = {character.id for character in result.characters}
    available = _available(result.campaign, details.include_dlc_anna, details.shura_choice)
    solver = FamilySolver(result.campaign, details.avatar_gender, available, selected, selected,
                          len(selected), details.parent_draft_policy)
    rules = tuple(tuple(RelationshipChoice(choice.marriages, choice.friendships) for choice in requirement.choices)
                  for requirement in details.class_requirements)
    solution = solver.solve(details.required_marriages + marriages, details.required_friendships + friendships,
                            rules, complete=complete)
    if solution is None:
        return MarriageValidation(False, "Relationships conflict with recruitment, marriage, friendship or class requirements")
    if result.required_support_character_ids:
        unmarked = replace(result, required_support_character_ids=())
        if not family_supports_feasible(result, details.required_marriages + marriages, complete,
                                       lambda pairs: bool(validate_fates_relationships(unmarked, pairs, friendships, complete=False))):
            return MarriageValidation(False, "The relationships cannot satisfy all required support partners")
    return MarriageValidation(True, "")
