"""Road-graph travel estimates from the published map's adjacent spaces."""
from collections import defaultdict, deque
from functools import lru_cache
from heapq import heappush, heappop
from .travel_data import PLACES, ROAD_CHAINS, COACH_CONNECTIONS, NODE_COUNT

# Named capital facilities do not require overworld travel.
CITY = {"dagsion", "arena", "tavern", "city streets", "stable", "shopping arcade",
        "upper temple row", "lower temple row", "theater", "thermae", "item shop",
        "armory", "gift shop", "inn", "crystal palace", "weapon shop", "blacksmith",
        "hightown", "exam proctor", "arena underground"}
GATES = {
    2: ("Xantha Stronghold", "Agris Stronghold", "Carmenta Stronghold", "South Zorto Stronghold"),
    3: ("Fort Hecatoncheires", "Kyklops Stronghold"),
    4: ("Ludria Stronghold", "Lemont Stronghold", "Musta Bridge", "Leiria Stronghold", "Sylvas Hold", "Liza Hold"),
    5: ("Fort Galcar", "Hugo Stronghold", "Kayen Stronghold", "Veletta Range Stronghold", "North Zorto Stronghold", "Phrygia Stronghold"),
    6: ("Libertas Stronghold", "Areus Stronghold", "Urkulu Stronghold", "Benyera Stronghold", "Ries South Stronghold", "Ries North Stronghold", "Pallas Bridge"),
    7: ("Grania Stronghold",),
}
CAI_CLOSED = ("Musta Bridge", "South Zorto Stronghold", "Kayen Stronghold", "Lemont Stronghold", "Sylvas Hold", "Liza Hold", "Ludria Stronghold")
CAI_QUEST_GATES = {"Hugo Stronghold": "q-104", "Veletta Range Stronghold": "q-104", "Fort Galcar": "q-104",
                   "Libertas Stronghold": "q-108"}

NODES = {name.casefold(): node for name, (node, _) in PLACES.items()}
GRAPH = {index: set() for index in range(NODE_COUNT)}
LAND = {index: set() for index in range(NODE_COUNT)}
for kind, chain in ROAD_CHAINS:
    for left, right in zip(chain, chain[1:]):
        GRAPH[left].add(right)
        GRAPH[right].add(left)
        if kind == "land":
            LAND[left].add(right)
            LAND[right].add(left)


def location_node(name):
    key = name.casefold()
    if key in CITY or "branch temple" in key or key.startswith("dagsion"):
        return NODES["dagsion"]
    return NODES.get(key)


def closed_nodes(route, renown, completed):
    closed = set()
    if route != "salvation":
        closed.update(NODES[name.casefold()] for level, names in GATES.items() if renown < level
                      for name in names if name.casefold() in NODES)
        if route == "cai":
            closed.update(NODES[name.casefold()] for name in CAI_CLOSED if name.casefold() in NODES)
            for name, quest in CAI_QUEST_GATES.items():
                node = NODES.get(name.casefold())
                if quest in completed:
                    closed.discard(node)
                else:
                    closed.add(node)
    return closed


@lru_cache(maxsize=4096)
def distance(start, end, route, renown, completed, land_only=True):
    """Shortest number of adjacent spaces under known checkpoint conditions."""
    closed = closed_nodes(route, renown, completed) - {end}
    graph = LAND if land_only else GRAPH
    visited = {start}
    pending = deque([(start, 0)])
    while pending:
        node, steps = pending.popleft()
        if node == end:
            return steps
        for neighbor in graph[node] - visited - closed:
            visited.add(neighbor)
            pending.append((neighbor, steps + 1))
    return None


@lru_cache(maxsize=4096)
def leg(start, end, route, renown, completed, allow_coach, land_only=True):
    """Minimize turns, breaking ties by fare; walking blocks contain three spaces."""
    if not allow_coach:
        spaces = distance(start, end, route, renown, completed, land_only)
        return ((spaces + 2) // 3, 0) if spaces is not None else None
    graph = LAND if land_only else GRAPH
    closed = closed_nodes(route, renown, completed) - {end}
    coaches = defaultdict(list)
    if allow_coach:
        for source, target, fare in COACH_CONNECTIONS:
            if route == "cai" and ("q-103" not in completed or any(name.startswith(("Aragona", "Cartodo", "Chiron"))
                                                                   for name in (source, target))):
                continue
            coaches[NODES[source.casefold()]].append((NODES[target.casefold()], fare))
    queue = [(0, 0, start, 0)]
    best = {}
    while queue:
        turns, cost, node, remaining = heappop(queue)
        state = (node, remaining)
        if state in best:
            continue
        best[state] = (turns, cost)
        if node == end:
            return turns, cost
        for neighbor in graph[node] - closed:
            next_turns = turns + int(remaining == 0)
            next_remaining = 2 if remaining == 0 else remaining - 1
            if (neighbor, next_remaining) not in best:
                heappush(queue, (next_turns, cost, neighbor, next_remaining))
        for neighbor, fare in coaches[node]:
            if neighbor not in closed and (neighbor, 0) not in best:
                heappush(queue, (turns + 1, cost + fare, neighbor, 0))
    return None


def outing(locations, route, renown, completed=(), battle=False, allow_coach=False):
    """Estimate a complete capital round trip, retaining uncertain connections.

    The graph covers adjacent map spaces. Unknown location aliases, road
    openings, sea/desert direction, carriage/teleport availability and
    dungeon interactions remain conditional; no shortcut is presumed.
    """
    capital = NODES["dagsion"]
    nodes = [location_node(place) for place in locations]
    if any(node is None for node in nodes):
        return None
    stops = [capital]
    for node in nodes:
        if node != stops[-1]:
            stops.append(node)
    if stops[-1] != capital:
        stops.append(capital)
    turns = 0
    fare = 0
    if len(stops) > 1:
        turns = 1  # leaving the capital; each departure from the capital is an action
        completed = tuple(sorted(set(completed) & (set(CAI_QUEST_GATES.values()) | {"q-103"})))
        for start, end in zip(stops, stops[1:]):
            result = leg(start, end, route, renown, completed, allow_coach)
            if result is None:
                # Sea and desert direction and story access remain conditional.
                result = leg(start, end, route, renown, completed, allow_coach, False)
            if result is None:
                return None
            elapsed, cost = result
            turns += elapsed
            fare += cost
            if end != capital:
                turns += 1
    return turns + int(battle), fare
