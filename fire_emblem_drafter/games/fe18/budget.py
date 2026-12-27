"""Shared recruitment and certification resource ledger."""

import re
from collections import Counter
from .calendar import TURNS, action_date, contact_turn, weekly_turns
from .data import QUESTS
from .game import QUEST_ITEMS, ROUTES, SOURCES
from .shop_data import SHOP_STOCK
from ...drafting.result import FortuneBudget, FortuneScheduleAction, FortuneItemRequirement

SUPPORT_POINTS = (0, 1, 400, 1400)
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
        self.renown = options.starting_renown_points
        self.initial_renown = options.starting_renown_points
        self.items = Counter(options.starting_inventory)
        self.initial_items = Counter(options.starting_inventory)
        self.points = Counter(options.starting_support_points)
        self.actions = []
        self.used = Counter()
        self.purchases = Counter()
        self.completed = set()
        self.completed_at = {}
        self.conditional = set()
        self.prior = set(options.completed_quests or ())
        self.assumed = route == "salvation"
        self.limit = TURNS.get(route, ())
        if options.completed_quests is None and not options.fresh_start and not self.assumed:
            self.prior = {q for q, row in QUESTS.items() if all(r in row[2] for r in ROUTES)
                          and not q.startswith("para-") and not row[8] and q not in QUEST_ITEMS}
        if self.assumed:
            self.conditional.add("Part III resources assumed available; exact dates and travel durations are unverified.")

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
               turns=0, conditional="", at=0):
        turn = max(self.used[chapter], at)
        if (turns or at) and chapter <= len(self.limit) and turn + turns > self.capacity(chapter):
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
        self.items.update(dict(items))
        self.points.update(dict(support))
        self.used[chapter] = max(self.used[chapter], turn + turns)
        if conditional:
            self.conditional.add(conditional)
        self.actions.append(FortuneScheduleAction(chapter, turn, action_date(self.route, chapter, turn),
                                                   action, tuple(units), location, gold, renown, tuple(items),
                                                   tuple(support), turns, bool(conditional)))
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
                    yield index, price, available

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
        return self.action(chapter, f"Obtain {item}", (unit,) if unit else (),
                           "; ".join(requirement.locations), items=((item, missing),),
                           gold=-missing * {"iron-sword": 1500, "iron-axe": 1500, "iron-spear": 1500, "iron-bow": 1500,
                                           "bronze-axe": 500, "pure-water": 500, "hingosh": 1500}.get(item, 0),
                           turns=4 if chapter <= len(self.limit) else 0, conditional=note)

    def complete(self, quest, chapter):
        self.completed.add(quest)
        self.completed_at[quest] = chapter

    def quest(self, quest, chapter):
        if quest in self.completed_at:
            return self.completed_at[quest] <= chapter
        if quest == "q-089" and not self.quest("q-079", chapter):
            return False
        row = QUESTS.get(quest)
        if not row or self.route not in row[2]:
            return False
        start, date, end, timed = row[2][self.route]
        if start is None and quest in ("q-121", "q-123", "q-125"):
            start = 4
            needed = {"q-121": 7, "q-123": 10, "q-125": 8}[quest]
            if self.renown_at(chapter) < renown_points(needed):
                return False
        if start is None or chapter < start or end is not None and chapter > end:
            return False
        if date and timed:
            planned_date = action_date(self.route, chapter, self.used[chapter])
            if planned_date and planned_date[:10] > date:
                return False
            if chapter > start and not planned_date:
                return False
        name, _, _, gold, renown, rewards, locations, battle, deliveries = row
        if quest in self.prior:
            if self.action(chapter, f"Prior quest reward: {name}", gold=gold, renown=renown, items=rewards,
                           conditional="Prior shared quest completion is assumed unless supplied explicitly."):
                self.complete(quest, chapter)
                return True
        requirements = Counter(dict(deliveries))
        if quest in QUEST_ITEMS:
            item, qty = QUEST_ITEMS[quest]
            requirements[item] = max(requirements[item], qty)
        # Reserve a complete outing before accepting a quest.
        travel = 8 if battle or locations and any("Dagsion" not in location for location in locations) else 1
        if self.used[chapter] + travel > self.capacity(chapter):
            return False
        for item, qty in requirements.items():
            if not self.acquire(item, qty, chapter):
                return False
        if date and timed:
            # A known completion deadline applies after travel and gathering,
            # not merely when the outing begins.
            finish_date = action_date(self.route, chapter, self.used[chapter] + travel)
            if finish_date and finish_date[:10] > date:
                return False
        deltas = Counter(dict(rewards))
        deltas.subtract(requirements)
        if self.action(chapter, f"Complete quest: {name}", location="; ".join(locations), gold=gold,
                       renown=renown, items=tuple(deltas.items()), turns=travel,
                       conditional=f"Confirm quest '{name}' travel, timing and prerequisites in game."):
            self.complete(quest, chapter)
            return True
        return False

    def finish(self):
        return FortuneBudget(tuple(sorted(self.actions, key=lambda row: (row.chapter, row.turn))), self.gold,
                             self.renown, tuple(sorted((key, value) for key, value in self.items.items() if value)),
                             tuple((chapter, self.used[chapter], cap) for chapter, cap in enumerate(self.limit, 1)),
                             tuple(sorted(self.completed)), tuple(sorted(self.conditional)), not self.conditional,
                             tuple(sorted(self.completed_at.items())))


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
        for q in sorted(ledger.prior | required_quests):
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
            # Temple audiences raise Renown; their exact windows depend on the route.
            if chapter >= 4:
                ledger.action(chapter, "Temple audiences", renown=200, turns=2,
                              conditional="Confirm temple audience availability during this chapter.")
            resets = weekly_turns(route, chapter)
            for index, turn in enumerate(resets):
                end = resets[index + 1] if index + 1 < len(resets) else ledger.capacity(chapter)
                if ledger.used[chapter] >= end:
                    continue
                eligible = [row for row in pending if row.unit not in planned and
                            (row.contact < chapter or contact_turn(route, chapter, row.month, row.date) <= turn)]
                for row in eligible:
                    if ledger.points[row.unit] < SUPPORT_POINTS[row.support]:
                        ledger.action(chapter, "Present liked gift", (row.unit,), "Dagsion", gold=-300,
                                      support=((row.unit, 65),), at=turn,
                                      conditional=f"Obtain a liked gift for {row.unit} within the allocated 300G.")
                needing = [row for row in eligible if ledger.points[row.unit] < SUPPORT_POINTS[row.support]]
                for index in range(0, min(len(needing), 6 if renown_level(ledger.renown) >= 3 else 4), 2):
                    units = tuple(row.unit for row in needing[index:index + 2])
                    if ledger.used[chapter] >= end:
                        break
                    ledger.action(chapter, "Share meal", units, "Dagsion", gold=-200,
                                  support=tuple((u, 60 if renown_level(ledger.renown) >= 9 else 52 if renown_level(ledger.renown) >= 5 else 40) for u in units), at=turn, turns=1,
                                  conditional="Confirm meal ingredients and support gain.")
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
