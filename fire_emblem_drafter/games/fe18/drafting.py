"""Seeded route/roster solving for Fortune's Weave."""

import random
from collections import defaultdict
from dataclasses import replace
from itertools import combinations
from ...drafting.engine import _slot_ids
from ...drafting.contract import DraftSearchExhausted, map_required
from ...drafting.result import (DraftEntry, DraftResult, ChapterCoverage, ClassAssignment, FortuneDetails,
                                FortuneRecruitment)
from .budget import plan_recruitments, item_requirement
from .calendar import action_date, DEADLINES, start_date
from .quest_data import completion_deadline, PARALOGUE_WINDOWS
from .classes import plan_classes
from .data import CHARACTERS, QUESTS
from .game import ROUTES, SALVATION, LORDS, route_recruits, salvation_recruits, story_chapters, quest_chapter, chapter_id, QUEST_ITEMS
from .supports import attainable_ranks, result_supports


def prior_records(options):
    routes = set(options.completed_routes if options.completed_routes is not None else
                 (() if options.fresh_start or options.prior_drafts or options.prior_recruits else ROUTES))
    if not routes <= set(ROUTES):
        raise ValueError("Unknown completed Flame Lord route")
    quests = set(options.completed_quests or ())
    records = defaultdict(dict)
    assume = options.prior_recruits is None and not options.prior_drafts and not options.fresh_start
    if assume:
        for route in routes:
            for unit in route_recruits(route):
                records[unit][route] = CHARACTERS[unit][2]
    for route, units in (options.prior_recruits or {}).items():
        if route not in ROUTES or not set(units) <= set(route_recruits(route)):
            raise ValueError("Invalid prior route roster")
        routes.add(route)
        for unit in units:
            records[unit][route] = CHARACTERS[unit][2]
    seen = set()
    for result in options.prior_drafts:
        if not isinstance(result, DraftResult) or result.game_id != "fe18" or result.campaign not in ROUTES or not result.fortunes_weave:
            raise ValueError("Prior drafts must be Fortune's Weave Parts I–II draft results")
        if result.campaign in seen:
            raise ValueError("Supply one prior draft per Flame Lord")
        seen.add(result.campaign)
        routes.add(result.campaign)
        for path in result.fortunes_weave.class_paths:
            records[path.character_id][result.campaign] = path.final_class_id
        quests.update(result.fortunes_weave.required_quest_ids)
        quests.update(result.fortunes_weave.budget.completed_quest_ids)
    return records, tuple(sorted(routes)), quests, assume


def recruitment_details(route, row, chapter, turn):
    year = 1454 if route == SALVATION else 1449
    first = f"{year}-{row.date}" if row.date else f"{year}-{row.month:02}" if row.month else ""
    if not first and route == SALVATION and start_date(route, row.contact):
        first = start_date(route, row.contact).date().isoformat()
    date = action_date(route, chapter, turn)
    items = list(row.items)
    items.extend(QUEST_ITEMS[q] for q in row.quests if q in QUEST_ITEMS)
    quest_deadlines = tuple((q, completion_deadline(q, route, QUESTS[q][2][route][1])) for q in row.quests if q in QUESTS and route in QUESTS[q][2]
                            and QUESTS[q][2][route][1])
    acceptance_windows = tuple((q, "1449-" + begin, "1449-" + end) for q in row.quests
                               for begin, end in PARALOGUE_WINDOWS.get(q, {}).get(route, ()))
    earliest = first if row.contact == row.earliest else ""
    if not earliest and start_date(route, row.earliest):
        earliest = start_date(route, row.earliest).date().isoformat()
    if acceptance_windows:
        earliest = max(earliest, min(begin for _, begin, _ in acceptance_windows))
    deadline = DEADLINES.get(route, {}).get(6 if route == SALVATION else 12, "") if row.earliest <= 12 else ""
    return FortuneRecruitment(row.unit, row.method, row.contact, first, row.earliest,
                              earliest, chapter, date, deadline,
                              row.renown, row.support, row.gold, tuple(item_requirement(*item) for item in items),
                              row.quests, row.choices, row.requirement, "day" if date else "month" if first else "chapter", quest_deadlines, acceptance_windows)


def solve_route(game, options, rng, route, explicit_required):
    if route == SALVATION:
        records, completed_routes, quests, assume = prior_records(options)
        recruits = salvation_recruits(records, completed_routes, quests, assume, options.item_purchase_discount, options.anna_shop_cleared)
    else:
        recruits = route_recruits(route)
        completed_routes = tuple(sorted(options.completed_routes if options.completed_routes is not None else
                                        (() if options.fresh_start else ROUTES)))
    required = _slot_ids(game, options.required_characters)
    excluded = _slot_ids(game, options.excluded_characters)
    if options.require_lords:
        required |= {unit for unit, row in recruits.items() if row.method == "lord"}
    if options.require_auto_recruits:
        required |= {unit for unit, row in recruits.items() if row.method in ("auto", "tutorial")}
    free = {unit for unit in (required if options.require_lords else _slot_ids(game, explicit_required)) if unit in LORDS and not options.lords_count_toward_size}
    candidates = set(recruits) - excluded
    if not required <= candidates or len(required - free) > options.team_size or options.team_size > len(candidates - free):
        raise ValueError("No legal Fortune's Weave roster satisfies required characters and team size")
    pool = sorted(candidates - required)
    rng.shuffle(pool)
    size = options.team_size - len(required - free)
    initial = set(story_chapters(route, recruits, {})[0].available_character_ids)
    gender = rng.choice(("m", "f")) if options.avatar_gender == "random" else options.avatar_gender
    # Prefer independently shuffled rosters; exhaust combinations for small
    # requests. Larger searches use bounded seeded sampling for practical API latency.
    tried = set()
    samples = [tuple(pool[:size])]
    samples.extend(tuple(sorted(rng.sample(pool, size))) for _ in range(250))
    samples.extend(combinations(pool, size) if size <= 2 else ())
    for extra in samples:
        selected = required | set(extra)
        key = frozenset(selected)
        if key in tried:
            continue
        tried.add(key)
        if options.require_chapter_coverage and not selected & initial:
            continue
        if options.require_recruit_supports:
            potential = defaultdict(set)
            for support in game.supports:
                if set(support.character_ids) <= selected and attainable_ranks(support, route, selected):
                    a, b = support.character_ids
                    potential[a].add(b)
                    potential[b].add(a)
            if any(not potential[unit] for unit in selected if recruits[unit].method == "optional"):
                continue
        plan = plan_recruitments(route, recruits, selected, options)
        if plan is None:
            continue
        ledger, planned, quest_ids = plan
        joins = {unit: chapter for unit, (chapter, _) in planned.items()}
        classes = plan_classes(route, recruits, selected, planned, options, rng, ledger, gender)
        if classes is None:
            continue
        paths, ledger = classes
        supports = result_supports(game, route, selected, paths, joins)
        partners = defaultdict(list)
        for support in supports:
            if support.conversation_ranks:
                a, b = support.character_ids
                partners[a].append(b)
                partners[b].append(a)
        if options.require_recruit_supports and any(not partners[unit] for unit in selected if recruits[unit].method == "optional"):
            continue
        quest_ids.update(q for path in paths for step in path.steps for q in step.quest_ids)
        quests = tuple(quest_chapter(route, q, ledger.completed_at[q], recruits, joins)
                       for q in sorted(quest_ids) if QUESTS[q][7] or q.startswith("para-") or q == "q-047")
        chapters = story_chapters(route, recruits, joins)
        optional = tuple(quest_chapter(route, q, data[2][route][0], recruits, joins)
                         for q, data in QUESTS.items() if q not in quest_ids and route in data[2]
                         and data[2][route][0] is not None and (data[7] or q.startswith("para-") or q == "q-047"))
        coverage = tuple(ChapterCoverage(chapter, tuple(sorted(selected & set(chapter.available_character_ids))))
                         for chapter in chapters + quests + optional)
        if options.require_chapter_coverage and not all(row.covered for row in coverage
               if map_required("fe18", row.chapter, options, {q.id for q in quests})):
            continue
        entries = tuple(DraftEntry(character.id, (replace(character, recruitment_chapter_ids=(chapter_id(route, joins[character.id]),),
                              recruitment_requirement=recruits[character.id].requirement),))
                        for character in game.characters if character.id in selected)
        details = FortuneDetails(tuple(recruitment_details(route, recruits[unit], *planned[unit]) for unit in sorted(selected)),
                                 paths, ledger.finish(), gender, completed_routes,
                                 tuple((unit, tuple(sorted(partners[unit]))) for unit in sorted(selected)),
                                 tuple(sorted(quest_ids)))
        assignments = tuple(ClassAssignment(path.character_id, path.recruitment_class_id, path.final_class_id,
                              intermediate_class_ids=tuple(step.class_id for step in path.steps[:-1])) for path in paths)
        return DraftResult(game.id, route, False, tuple(e for e in entries if e.id not in free),
                           tuple(e for e in entries if e.id in free), supports, (), quests, coverage,
                           coverage_feasible=all(row.covered for row in coverage), class_assignments=assignments,
                           fortunes_weave=details)
    raise DraftSearchExhausted(f"No feasible Fortune's Weave draft found for {route} within the bounded search")


def draft_fortunes_weave(game, options, explicit_required=()):
    if options.route_choices:
        raise ValueError("Select a Flame Lord via campaign or campaign_pool")
    options = replace(options, avatar_gender={"male": "m", "female": "f"}.get(options.avatar_gender, options.avatar_gender))
    if options.avatar_gender not in ("m", "f", "random"):
        raise ValueError("avatar_gender must be m, f or random")
    for value in (options.starting_gold, options.starting_renown_points, *options.starting_inventory.values(),
                  *options.starting_support_points.values()):
        if type(value) is not int or value < 0:
            raise ValueError("Starting resources must be nonnegative integers")
    if set(options.completed_quests or ()) - set(QUESTS):
        raise ValueError("Unknown completed quest")
    if options.completed_routes is not None and not set(options.completed_routes) <= set(ROUTES):
        raise ValueError("Unknown completed Flame Lord route")
    if options.campaign != "salvation" and (options.prior_drafts or options.prior_recruits is not None):
        raise ValueError("Prior draft records are only accepted for Salvation")
    if type(options.item_purchase_discount) is not int or type(options.dining_discount) is not int or options.item_purchase_discount not in (0, 10, 20, 30) or options.dining_discount not in (0, 20, 40):
        raise ValueError("Unsupported item purchase or dining discount")
    rng = random.Random(options.seed)
    return solve_route(game, options, rng, options.campaign, explicit_required)
