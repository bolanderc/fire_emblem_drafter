"""Shared recruitment and certification resource ledger."""

import re
from collections import Counter
from datetime import datetime
from copy import copy
from dataclasses import replace
from .calendar import TURNS, action_date, contact_turn, weekly_turns, fit_turn
from .quest_data import DELIVERIES, PREREQUISITES, PARALOGUE_WINDOWS, completion_deadline, RELIEF_REWARDS, CLEAR_REQUIREMENTS, NEGOTIATION_QUESTS, TEMPLE_RESTORATIONS
from .recruit_support import gift_points, meal_points, pair_affinity, meal_price
from .travel import outing
from .gift_data import GIFT_CHOICES
from .data import QUESTS
from .game import QUEST_ITEMS, ROUTES, SOURCES
from .shop_data import SHOP_STOCK
from ...drafting.result import FortuneBudget, FortuneScheduleAction, FortuneItemRequirement

SUPPORT_POINTS = (0, 1, 400, 1400)
ITEM_LOCATIONS = {
    "dates": ("Baina Oasis",), "giants-meat": ("Sand-Shadow Fort",), "glirmosa": ("Zephyr Hills",),
    "sandworm-meat": ("Heretics' Cave", "Gila Village"), "kothar-gar": ("Kothar Lake",),
    "paradise-fish": ("Lake Brontes",), "hingosh": ("Baina Oasis",),
    "violet-brooch": ("Axion Gorge",), "rare-ginji": ("Mount Aegina",),
    "mothers-gift": ("Corroios Fort Ruins",), "monument-verse": ("Secret Altar", "Atla Peak"),
}
LICENSES = {"beginner": (300, 4), "specialty": (500, 6), "advanced": (3000, 10), "master": (8000, 2)}
DIVINE_ITEMS = dict(zip(("the-blade", "the-apsara", "the-eternal", "the-godhand", "the-calamity",
                        "the-trident", "the-cavalier", "the-avatar"),
                       ("demonic-swordguard", "muses-necklace", "scales-of-judgement", "emperors-sash",
                        "crystal-of-darkness", "trident", "divinium-saddle", "lotus-of-reincarnation")))


def renown_points(level):
    return max(0, 800 + 1000 * (level - 2)) if level >= 2 else 0


def renown_level(points):
    return min(12, 2 + (points - 800) // 1000) if points >= 800 else 1


def item_requirement(item, quantity):
    shops = tuple(dict.fromkeys(f"{location} ({price}G)" for name, location, price, _, _, _ in SHOP_STOCK if name == item))
    return FortuneItemRequirement(item, quantity, SOURCES.get(item, ()) + shops, item not in {"bronze-axe", "pure-water"})


class Ledger:
    def __init__(self, route, options):
        self.route = route
        self.gold = options.starting_gold
        self.initial_gold = options.starting_gold
        self.renown = min(10800, options.starting_renown_points)
        self.initial_renown = self.renown
        self.relief = 0
        self.items = Counter(options.starting_inventory)
        self.initial_items = Counter(options.starting_inventory)
        self.points = Counter(options.starting_support_points)
        self.actions = []
        self.used = Counter()
        self.purchases = Counter()
        self.completed = set()
        self.completed_at = {}
        self.accepted = set()
        self.audiences = set()
        self.restored = set()
        self.item_discount = options.item_purchase_discount
        self.dining_discount = options.dining_discount
        self.allow_coach = not options.fresh_start and route != "salvation"
        self.conditional = set()
        self.prior = set(options.completed_quests or ())
        completed_routes = options.completed_routes if options.completed_routes is not None else (() if options.fresh_start else ROUTES)
        self.other_clears = len(set(completed_routes) - {route})
        self.assumed = route == "salvation"
        self.limit = TURNS.get(route, ())
        if options.completed_quests is None and self.other_clears and not self.assumed:
            self.prior = {q for q, row in QUESTS.items() if all(r in row[2] for r in ROUTES)
                          and not q.startswith("para-") and not row[8] and q not in QUEST_ITEMS
                          and self.other_clears >= CLEAR_REQUIREMENTS.get(q, 0)}
        if self.assumed:
            self.conditional.add("Part III resources assumed available; road openings and reconstruction may affect travel.")

    def capacity(self, chapter):
        return self.limit[chapter - 1] if chapter <= len(self.limit) else 0

    def renown_at(self, chapter):
        return self.initial_renown + sum(action.renown_delta for action in self.actions if action.chapter <= chapter)

    def available_gold(self, chapter):
        balance = self.initial_gold
        minimum = None
        for action in sorted(self.actions, key=lambda row: (row.chapter, row.turn)):
            if action.chapter > chapter and minimum is None:
                minimum = balance
            balance += action.gold_delta
            if action.chapter > chapter:
                minimum = min(minimum, balance)
        return balance if minimum is None else minimum

    def available_item(self, item, chapter):
        balance = self.initial_items[item]
        minimum = None
        for action in sorted(self.actions, key=lambda row: (row.chapter, row.turn)):
            if action.chapter > chapter and minimum is None:
                minimum = balance
            balance += dict(action.item_deltas).get(item, 0)
            if action.chapter > chapter:
                minimum = min(minimum, balance)
        return balance if minimum is None else minimum

    def action(self, chapter, action, units=(), location="", gold=0, renown=0, items=(), support=(),
               turns=0, conditional="", at=0, relief=0):
        turn = fit_turn(self.route, chapter, max(self.used[chapter], at), turns)
        if turn is None or ((turns or at) and chapter <= len(self.limit) and turn + turns > self.capacity(chapter)):
            return False
        if any(self.available_item(item, chapter) + quantity < 0 for item, quantity in items):
            return False
        if self.available_gold(chapter) + gold < 0:
            if not self.assumed:
                return False
            funding = -(self.available_gold(chapter) + gold)
            self.gold += funding
            self.actions.append(FortuneScheduleAction(chapter, turn, "", "Assumed Part III funding",
                                                       gold_delta=funding, conditional=True))
        self.gold += gold
        self.renown += renown
        relief = min(relief, 9000 - self.relief)
        self.relief += relief
        self.items.update(dict(items))
        self.points.update(dict(support))
        self.used[chapter] = max(self.used[chapter], turn + turns)
        if conditional:
            self.conditional.add(conditional)
        self.actions.append(FortuneScheduleAction(chapter, turn, action_date(self.route, chapter, turn),
                                                   action, tuple(units), location, gold, renown, tuple(items),
                                                   tuple(support), turns, bool(conditional), relief))
        if not self.assumed and self.renown > 10800:
            balance = self.initial_renown
            for index in sorted(range(len(self.actions)), key=lambda i: (self.actions[i].chapter, self.actions[i].turn)):
                row = self.actions[index]
                credited = min(row.renown_delta, max(0, 10800 - balance))
                if credited != row.renown_delta:
                    self.actions[index] = replace(row, renown_delta=credited)
                balance += credited
            self.renown = balance
        return True

    def stock(self, item, chapter):
        for index, (name, location, price, cap, refill, condition) in enumerate(SHOP_STOCK):
            if name != item or location != "Dagsion":
                continue
            if self.assumed != ("Part 3" in condition):
                continue
            if "Part 2" in condition:
                continue
            if ("not Cai's Path" in condition and self.route == "cai"
                    or "Cai's Path" in condition and "not Cai's Path" not in condition and self.route != "cai"):
                continue
            start = re.search(r"from (?:chapter|section) (\d+)", condition, re.I)
            first = int(start[1]) if start else (1 if self.assumed else 4)
            end = re.search(r"(?:until|through) (?:chapter|section) (\d+)", condition, re.I)
            if chapter < first or (end and chapter > int(end[1])):
                continue
            available = cap
            # Restock only the amount that fits on the shelf and account for
            # purchases already assigned to this shop in earlier chapters.
            for when in range(first, chapter + 1):
                if when > first:
                    available = min(cap, available + refill)
                available -= self.purchases[index, when]
            if available > 0:
                future = [when for shop, when in self.purchases if shop == index and when > chapter]
                remainder = available
                for when in range(chapter + 1, max(future, default=chapter) + 1):
                    remainder = min(cap, remainder + refill) - self.purchases[index, when]
                    available = min(available, remainder)
                if available > 0:
                    yield index, price * (100 - self.item_discount) // 100, available

    def acquire(self, item, amount, chapter, unit="", conditional=True):
        missing = max(0, amount - self.available_item(item, chapter))
        for index, price, available in self.stock(item, chapter):
            quantity = min(missing, available, self.available_gold(chapter) // price if not self.assumed else missing)
            if quantity and self.action(chapter, f"Purchase {item}", (unit,) if unit else (), "Dagsion",
                                        -price * quantity, items=((item, quantity),)):
                self.purchases[index, chapter] += quantity
                missing -= quantity
            if not missing:
                return True
        if not missing:
            return True
        if not conditional:
            return False
        requirement = item_requirement(item, missing)
        if not requirement.locations and item not in DIVINE_ITEMS.values() and item != "dancer-s-necklace":
            return False
        note = f"Obtain {missing} {item} from " + ("; ".join(requirement.locations) or "the limited certification unlock")
        travel, fare = (4 if chapter <= len(self.limit) else 0), 0
        if unit and item in ITEM_LOCATIONS:
            estimates = [outing((place,), self.route, renown_level(self.renown_at(chapter)), self.completed,
                                allow_coach=self.allow_coach and chapter >= 4)
                         for place in ITEM_LOCATIONS[item]]
            feasible = [estimate for estimate in estimates if estimate is not None]
            if feasible:
                travel, fare = min(feasible)
                note += "; graph-based travel and conditional gathering."
        price = {"iron-sword": 1500, "iron-axe": 1500, "iron-spear": 1500, "iron-bow": 1500,
                 "bronze-axe": 500, "pure-water": 500, "hingosh": 1500, "building-materials": 500}.get(item, 0)
        if item == "angelica":
            note += "; gather remaining supplies, one sold at Messalina Orchards."
        return self.action(chapter, f"Obtain {item}", (unit,) if unit else (),
                           "; ".join(requirement.locations), items=((item, missing),),
                           gold=-missing * price - fare, turns=travel, conditional=note)

    def complete(self, quest, chapter):
        self.completed.add(quest)
        self.completed_at[quest] = chapter

    def quest(self, quest, chapter):
        if quest in self.completed_at:
            return self.completed_at[quest] <= chapter
        trial = copy(self)
        for name in ("items", "points", "actions", "used", "purchases", "completed", "completed_at",
                     "accepted", "conditional", "audiences", "restored"):
            setattr(trial, name, copy(getattr(self, name)))
        if trial._quest(quest, chapter):
            self.__dict__.update(trial.__dict__)
            return True
        if quest in trial.accepted and quest not in self.accepted and all(q in self.completed for q in PREREQUISITES.get(quest, ())):
            name = QUESTS[quest][0]
            acceptance = next(row for row in trial.actions if row.action == f"Accept quest: {name}")
            if self.action(chapter, acceptance.action, location=acceptance.location, at=acceptance.turn):
                self.accepted.add(quest)
        return False

    def _quest(self, quest, chapter):
        if not all(self.quest(prereq, chapter) for prereq in PREREQUISITES.get(quest, ())):
            return False
        row = QUESTS.get(quest)
        if not row or self.route not in row[2] or (quest not in self.prior and self.other_clears < CLEAR_REQUIREMENTS.get(quest, 0)):
            return False
        start, date, end, timed = row[2][self.route]
        if start is None and quest in ("q-121", "q-123", "q-125"):
            start = 4
            needed = {"q-121": 7, "q-123": 10, "q-125": 8}[quest]
            if self.renown_at(chapter) < renown_points(needed):
                return False
        if start is None or chapter < start or end is not None and chapter > end:
            return False
        accepted_windows = PARALOGUE_WINDOWS.get(quest, {}).get(self.route, ())
        if accepted_windows and quest not in self.accepted:
            for first, last in accepted_windows:
                at = max(self.used[chapter], contact_turn(self.route, chapter, 0, first))
                planned_date = action_date(self.route, chapter, at)
                if at < self.capacity(chapter) and planned_date and "1449-" + first <= planned_date[:10] <= "1449-" + last:
                    if self.action(chapter, f"Accept quest: {row[0]}", location="Dagsion", at=at):
                        self.accepted.add(quest)
                        break
            else:
                return False
        date = completion_deadline(quest, self.route, date)
        if date and timed:
            planned_date = action_date(self.route, chapter, self.used[chapter])
            if planned_date and planned_date[:10] > date:
                return False
            if chapter > start and not planned_date:
                return False
        name, _, _, gold, renown, rewards, locations, battle, deliveries = row
        if quest == "q-074":
            locations = ("Dagsion", "Klytius Plains") if self.route == "cai" else ("Dagsion", "Baina Oasis")
            gold -= 0 if self.route == "cai" else 1400
        if quest in self.prior:
            if self.action(chapter, f"Prior quest reward: {name}", gold=gold, renown=renown, items=rewards,
                           conditional="Prior shared quest completion is assumed unless supplied explicitly."):
                self.complete(quest, chapter)
                return True
        for temple, material in TEMPLE_RESTORATIONS.get(quest, ()):
            if not self.restore_temple(temple, material, chapter):
                return False
        if quest == "q-086":
            if not self.action(chapter, "Learn Fimbulvetr Night from the priest's tome", location="Jurah's Temple",
                               conditional="Teach the spell to an available unit before entering Iapetus Cavern."):
                return False
        requirements = Counter(dict(deliveries))
        for item, quantity in DELIVERIES.get(quest, ()):
            requirements[item] = max(requirements[item], quantity)
        if quest in QUEST_ITEMS:
            item, qty = QUEST_ITEMS[quest]
            requirements[item] = max(requirements[item], qty)
        estimate = outing(locations, self.route, renown_level(self.renown_at(chapter)), self.completed, battle,
                          self.allow_coach and chapter >= 4)
        travel_source = "graph-based travel"
        if estimate is None:
            travel = 8 if battle or locations and any("Dagsion" not in location for location in locations) else 1
            fare = 0
            travel_source = "estimated travel: map alias or route unlock unresolved"
        else:
            travel, fare = estimate
        if fit_turn(self.route, chapter, self.used[chapter], travel) is None or self.used[chapter] + travel > self.capacity(chapter):
            return False
        for item, qty in requirements.items():
            if not self.acquire(item, qty, chapter):
                return False
        if date and timed:
            # A known completion deadline applies after travel and gathering,
            # not merely when the outing begins.
            start_turn = fit_turn(self.route, chapter, self.used[chapter], travel)
            if start_turn is None:
                return False
            finish_date = action_date(self.route, chapter, start_turn + travel)
            if finish_date and finish_date[:10] > date:
                return False
        if fare and not self.action(chapter, "Carriage fares: " + name, location="; ".join(locations), gold=-fare,
                                    conditional="Confirm inherited posthouse access before buying carriage tickets."):
            return False
        deltas = Counter(dict(rewards))
        deltas.subtract(requirements)
        if self.action(chapter, f"Complete quest: {name}", location="; ".join(locations), gold=gold,
                       renown=renown, items=tuple(deltas.items()), turns=travel,
                       conditional=f"Confirm quest '{name}' {travel_source}, roads and prerequisites in game.",
                       relief=RELIEF_REWARDS.get(quest, 0)):
            self.complete(quest, chapter)
            return True
        return False

    def restore_temple(self, temple, material, chapter):
        if temple in self.restored:
            return True
        if not self.acquire(material, 1, chapter):
            return False
        estimate = outing((temple,), self.route, 1, self.completed)
        travel, fare = estimate if estimate else (8, 0)
        if not self.action(chapter, "Restore " + temple, location=temple, gold=-fare,
                           items=((material, -1),), turns=travel + 4,
                           conditional="Confirm restoration material source, travel and four-turn rebuilding period."):
            return False
        self.action(chapter, "Restoration reward: " + temple, location=temple, gold=5000)
        self.restored.add(temple)
        return True

    def give_gift(self, unit, chapter, turn):
        choices = GIFT_CHOICES.get(unit, ())
        owned = next((item for item, _ in choices if self.available_item(item, chapter) > 0), None)
        points = gift_points("like")
        if owned:
            return self.action(chapter, "Present liked gift: " + owned, (unit,), "Dagsion",
                               items=((owned, -1),), support=((unit, points),), at=turn)
        if choices:
            item, price = choices[0]
            return self.action(chapter, "Present liked gift: " + item, (unit,), "Dagsion",
                               gold=-price * (100 - self.item_discount) // 100,
                               support=((unit, points),), at=turn,
                               conditional=f"Obtain {item} for {unit} at the documented price; confirm stock.")
        return self.action(chapter, "Present liked gift", (unit,), "Dagsion", gold=-300,
                           support=((unit, points),), at=turn,
                           conditional=f"Obtain a liked gift for {unit} within the allocated 300G.")

    def temple_audiences(self, chapter, turn, end):
        thresholds = (2, 4, 6, 8, 9, 10)
        attendance = (("Mars", 1), ("Smyrnos", 2), ("Jurah", 3), ("Kalla", 4))
        for at in range(max(self.used[chapter], turn), end):
            date = action_date(self.route, chapter, at)
            if not date:
                return
            weekday = datetime.fromisoformat(date).weekday()
            for god, day in attendance:
                if weekday not in (day, 6):
                    continue
                for level in thresholds:
                    if level > renown_level(self.renown_at(chapter)):
                        break
                    key = (god, level)
                    if key not in self.audiences and self.action(chapter, f"{god} audience (Renown {level})",
                                                                 location="Dagsion", renown=50, at=at):
                        self.audiences.add(key)
            if all((god, level) in self.audiences for god, _ in attendance
                   for level in thresholds if level <= renown_level(self.renown_at(chapter))):
                break

    def finish(self):
        return FortuneBudget(tuple(sorted(self.actions, key=lambda row: (row.chapter, row.turn))), self.gold,
                             self.renown, tuple(sorted((key, value) for key, value in self.items.items() if value)),
                             tuple((chapter, self.used[chapter], cap) for chapter, cap in enumerate(self.limit, 1)),
                             tuple(sorted(self.completed)), tuple(sorted(self.conditional)), not self.conditional,
                             tuple(sorted(self.completed_at.items())), self.relief)


def plan_recruitments(route, recruits, selected, options):
    ledger = Ledger(route, options)
    planned = {}
    required_quests = set()
    last = 6 if route == "salvation" else 12
    for unit in sorted(selected):
        row = recruits[unit]
        if row.method != "optional" or row.earliest > last:
            planned[unit] = (row.earliest, 0)
        required_quests.update(row.quests)
    for chapter in range(1, last + 1):
        if chapter > 1 and route != "salvation":
            ledger.action(chapter, "Previous story battle Renown", renown=500)
        for q in sorted(ledger.prior - required_quests):
            row = QUESTS[q]
            if route in row[2] and row[2][route][0] == chapter:
                ledger.quest(q, chapter)
        pending = sorted((recruits[u] for u in selected if u not in planned and recruits[u].contact <= chapter),
                         key=lambda row: (-row.support, row.earliest, row.unit))
        if route != "salvation":
            # Undertake documented income quests if necessary. Every reward is
            # paired with an action and a reservation of campaign time.
            for q, data in QUESTS.items():
                window = data[2].get(route)
                if not window or window[0] != chapter or q in required_quests or q.startswith("para-"):
                    continue
                if data[3] or data[4]:
                    if ledger.renown < max([renown_points(row.renown) for row in pending] + [renown_points(8)]) or ledger.gold < 20000:
                        ledger.quest(q, chapter)
            resets = weekly_turns(route, chapter)
            for index, turn in enumerate(resets):
                end = resets[index + 1] if index + 1 < len(resets) else ledger.capacity(chapter)
                if ledger.used[chapter] >= end:
                    continue
                eligible = [(row, contact_turn(route, chapter, row.month, row.date) if row.contact == chapter else 0)
                            for row in pending if row.unit not in planned]
                eligible = [(row, contact) for row, contact in eligible if contact < end]
                for row, contact in sorted(eligible, key=lambda value: (value[1], value[0].unit)):
                    if ledger.points[row.unit] < SUPPORT_POINTS[row.support]:
                        ledger.give_gift(row.unit, chapter, max(turn, contact))
                dishes = 3 if renown_level(ledger.renown_at(chapter)) >= 3 else 2
                for _ in range(dishes):
                    needing = [(row, contact) for row, contact in eligible
                               if 0 < ledger.points[row.unit] < SUPPORT_POINTS[row.support]]
                    if not needing:
                        break
                    needing.sort(key=lambda value: (ledger.points[value[0].unit] - SUPPORT_POINTS[value[0].support],
                                                    value[0].earliest, value[0].unit))
                    units = tuple(row.unit for row, _ in needing[:2])
                    at = max(turn, ledger.used[chapter], *(contact for _, contact in needing[:2]))
                    if not ledger.action(chapter, "Share meal", units, "Dagsion",
                                         gold=-meal_price(action_date(route, chapter, at), route, ledger.dining_discount),
                                         support=tuple((u, meal_points("dislike", "dislike", renown_level(ledger.renown_at(chapter)),
                                                                      pair_affinity(route, u))) for u in units), at=at):
                        break
                if chapter >= 4:
                    ledger.temple_audiences(chapter, turn, end)
        for q in sorted(required_quests - ledger.completed):
            negotiation = next((recruits[unit] for unit, quests in NEGOTIATION_QUESTS.items() if q in quests and unit in selected), None)
            if negotiation and not ledger.assumed and (ledger.points[negotiation.unit] < SUPPORT_POINTS[negotiation.support]
                    or ledger.renown_at(chapter) < renown_points(negotiation.renown)):
                continue
            ledger.quest(q, chapter)
        for row in pending:
            if row.earliest > chapter or ledger.renown < renown_points(row.renown) and not ledger.assumed:
                continue
            if ledger.points[row.unit] < SUPPORT_POINTS[row.support] and not ledger.assumed:
                continue
            if not all(ledger.quest(q, chapter) for q in row.quests):
                continue
            if any(not ledger.acquire(item, qty, chapter, row.unit) for item, qty in row.items):
                continue
            at = contact_turn(route, chapter, row.month, row.date) if row.contact == chapter else 0
            if chapter <= len(ledger.limit) and at >= ledger.capacity(chapter) and row.date:
                continue
            if ledger.action(chapter, "Recruit " + row.unit, (row.unit,), "Dagsion", gold=-row.gold,
                             items=tuple((item, -qty) for item, qty in row.items), at=at,
                             conditional=row.requirement if route == "salvation" and row.requirement else ""):
                planned[row.unit] = (chapter, max(at, ledger.used[chapter]))
    if set(planned) != selected or not required_quests <= ledger.completed:
        return None
    return ledger, planned, required_quests
