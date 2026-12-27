"""Common campaign, retainer, support and map-coverage contract."""

from collections import defaultdict
from dataclasses import replace
from itertools import combinations

# Named campaign companions. This is a deliberately small narrative grouping:
# a character's automatic join method alone never places them in this group.
RETAINERS = {
    "fe7": {"lyn": ("kent", "sain"), "eliwood": ("marcus", "lowen"), "hector": ("oswin", "matthew", "serra")},
    "fe8": {"eirika": ("seth", "franz"), "ephraim": ("forde", "kyle"), "creature-campaign": ("seth", "forde", "kyle")},
    "fe9": {"story": ("titania", "soren", "oscar", "boyd"), "trial-maps": ("titania", "soren", "oscar", "boyd")},
    "fe10": {"story": ("sothe", "titania", "soren")},
    "fe11": {"normal": ("jagen", "cain", "abel", "gordin", "frey", "draug"),
             "hard": ("jagen", "cain", "abel", "gordin", "draug")},
    "fe13": {"story": ("frederick", "lissa")},
    "fe14": {route: ("jakob", "felicia") for route in ("birthright", "conquest", "revelation")},
    "fe15": {route: ("lukas", "mae", "boey", "genny") for route in ("story", "act6")},
    "fe16": {"crimson-flower": ("hubert",), "silver-snow": ("flayn",), "azure-moon": ("dedue",),
             "verdant-wind": ("hilda",), "cindered-shadows": ("balthus", "constance", "hapi")},
    "fe17": {"story": ("vander", "clanne", "framme")},
    "fe18": {"cai": ("peter", "tialla"), "dietrich": ("fabio", "esmeralda"),
             "theodora": ("bonaventure", "tobias"), "leda": ("buccar", "mu", "sirocco"),
             "salvation": ("hong-hua", "troy")},
}
SIDE_CAMPAIGNS = {"lyn", "creature-campaign", "trial-maps", "act6", "cindered-shadows", "salvation"}

# Explicit exceptions to ordinary combat coverage. Other restricted maps
# remain subject to their actual deployment constraints.
SCRIPTED_FREE = {
    "fe7": {"lyn:p": ("lyn",), "eliwood:29x": (), "hector:31x": ()},
    "fe9": {"story:p": ("ike",)},
    "fe10": {"story:1-9": ("micaiah", "black-knight")},
    "fe11": {f"normal:p{n}": ("marth",) for n in range(1, 5)},
    "fe13": {"story:premonition": ("chrom", "robin"), "story:p": ("chrom", "robin")},
    "fe14": {f"{route}:{number}": ("corrin",) for route in ("birthright", "conquest", "revelation") for number in ("0", "1", "2", "3", "4", "5")},
    "fe15": {"0:tutorial": ("mycen", "alm", "celica"), **{f"5:vault-{n}": ("alm",) for n in (1, 2, 3)},
             "dlc:outpost-rescue": (), "dlc:siege-zofia-castle": (), "dlc:flight-from-ruins": ()},
    "fe16": {f"{route}:0": ("byleth", "edelgard", "dimitri", "claude") for route in ("crimson-flower", "silver-snow", "azure-moon", "verdant-wind")},
    "fe17": {"story:0": ("alear",)},
}
for campaign in ("birthright", "conquest", "revelation"):
    for number in ("dlc-royal-royale", "dlc-grandmaster"):
        SCRIPTED_FREE["fe14"][f"{campaign}:{number}"] = ()


class DraftSearchExhausted(ValueError):
    """A bounded search did not establish whether a legal draft exists."""


def retainer_ids(game, options):
    units = set(RETAINERS.get(game.id, {}).get(options.campaign, ()))
    if game.id == "fe7" and getattr(options, "include_lyn", False):
        units.update(RETAINERS["fe7"]["lyn"])
    return units


def retainer_options(game, options):
    """Yield required retainer groups and legal casualty reservations."""
    if not options.require_retainers:
        yield options, ()
        return
    units = retainer_ids(game, options)
    if not units:
        raise ValueError("Retainer requirements are unavailable for this campaign")
    if game.id == "fe11" and options.campaign == "normal":
        from ..games.fe11.data import PROLOGUE_COMPANIONS
        # Each mandatory casualty is an undrafted companion. Norne requires
        # a second casualty; preserve explicit character constraints.
        for count in (1, 2):
            for losses in combinations(sorted(PROLOGUE_COMPANIONS), count):
                if set(losses) & set(options.required_characters):
                    continue
                retained = units - set(losses)
                extra = {"norne"} if count == 2 else set()
                blocked = set(losses) | ({"norne"} if count == 1 else set())
                yield replace(options, required_characters=tuple(sorted(set(options.required_characters) | retained | extra)),
                              excluded_characters=tuple(sorted(set(options.excluded_characters) | blocked))), tuple(sorted(retained))
    else:
        yield replace(options, required_characters=tuple(sorted(set(options.required_characters) | units))), tuple(sorted(units))


def is_exempt(game_id, chapter):
    return chapter.id in SCRIPTED_FREE.get(game_id, {})


def map_required(game_id, chapter, options, required_ids=()):
    if is_exempt(game_id, chapter):
        return False
    if not chapter.optional or chapter.campaign in ("trial-maps", "creature-campaign"):
        return True
    return options.coverage_scope == "reachable" or (
        options.coverage_scope == "required" and chapter.id in required_ids)


def prerequisite_map_ids(entries, chapters):
    """Required optional recruitment maps when no mandatory alternative exists."""
    indexed = {chapter.id: chapter for chapter in chapters}
    required = set()
    for entry in entries:
        for character in entry.characters:
            joins = [indexed[cid] for cid in character.recruitment_chapter_ids if cid in indexed]
            if joins and all(chapter.optional for chapter in joins) and len(joins) == 1:
                required.add(joins[0].id)
    return required


def support_partners(result):
    selected = {c.id for c in result.characters if not c.free}
    partners = defaultdict(set)
    for support in result.supports:
        a, b = support.character_ids
        if not {a, b} <= selected:
            continue
        if result.game_id == "fe18" and not support.conversation_ranks:
            continue
        if result.game_id == "fe11" and not support.maximum_rank:
            continue
        if result.game_id == "fe9" and support.chapter_requirements and sum(
                {a, b} <= set(row.usable_character_ids) for row in result.chapter_coverage) < support.chapter_requirements[0]:
            continue
        if result.game_id not in ("fe13", "fe14", "fe16", "fe18") and not any({a, b} <= set(row.usable_character_ids) for row in result.chapter_coverage):
            continue
        partners[a].add(b)
        partners[b].add(a)
    return tuple((unit, tuple(sorted(partners[unit]))) for unit in sorted(selected))


# Units with unconditional recruitment are exempt from needing a support
# partner. Lists are scoped to route where automatic availability differs.
AUTO = {
    "fe7": {
        "lyn": "lyn kent sain florina wil serra erk rath matthew nils lucius wallace",
        "eliwood": "eliwood hector lyn marcus lowen rebecca bartre dorcas oswin serra matthew florina wil kent sain dart ninian nils isadora pent louise athos",
        "hector": "eliwood hector lyn marcus lowen rebecca bartre dorcas oswin serra matthew florina wil kent sain dart ninian nils isadora pent louise athos",
    },
    "fe8": {
        "eirika": "eirika ephraim seth franz gilliam vanessa moulder neimi artur lute natasha forde kyle tana saleh ewan duessel knoll myrrh",
        "ephraim": "eirika ephraim seth franz gilliam vanessa moulder neimi artur lute natasha forde kyle tana innes gerik tethys saleh knoll myrrh",
    },
    "fe9": {"story": "ike titania oscar boyd rhys soren mist rolf tormod muarim tanith ranulf bastian lucia elincia ena nasir"},
    "fe10": {"story": "micaiah edward leonardo nolan laura sothe ilyana volug tauroneo jill zihark rafiel nailah elincia marcia nealuchi leanne brom nephenee lucia lethe mordecai geoffrey kieran astrid makalov ike titania soren mist rolf boyd oscar shinon gatrie rhys mia ranulf kyza lyre reyson janaff ulki sigrun tanith skrimir sanaki naesala tibarn kurthnaga ena bastian caineghis giffca"},
    "fe11": {
        "normal": "marth jagen cain abel frey draug caeda ogma barst bord cord julian lena hardin wolf sedgar roshea vyland caesar radd midia dolph macellan tomas boah elice gotoh",
        "hard": "marth jagen cain abel gordin draug caeda ogma barst bord cord julian lena hardin wolf sedgar roshea vyland caesar radd midia dolph macellan tomas boah elice gotoh",
    },
    "fe13": {"story": "chrom robin lissa frederick sully virion stahl vaike miriel sumia lonqu ricken maribelle panne cordelia gregor nowi olivia cherche henry lucina basilio flavia"},
    "fe14": {
        "birthright": "corrin jakob felicia azura rinkah sakura hana subaki silas saizo orochi hayato takumi kagero kaden ryoma scarlet shura",
        "conquest": "corrin jakob felicia azura elise silas arthur effie odin niles camilla selena beruka kaze laslow peri benny charlotte leo gunter xander",
        "revelation": "corrin jakob felicia azura gunter sakura hana subaki kaze rinkah hayato takumi oboro hinata kagero camilla selena beruka kaden keaton elise arthur effie silas ryoma hinoka azama setsuna xander leo odin laslow peri niles",
    },
    "fe15": {route: "alm celica lukas gray tobin clair clive mycen mae boey saber conrad" for route in ("story", "act6")},
}

def automatic_ids(result):
    game, campaign = result.game_id, result.campaign
    if game == "fe18":
        return {row.character_id for row in result.fortunes_weave.recruitments if row.method in ("auto", "tutorial", "lord")}
    if game == "fe16":
        return {row.character_id for row in result.three_houses.recruitments if row.method in ("automatic", "house")}
    if game == "fe17":
        return {row.character_id for row in result.engage.recruitments
                if row.requirement.startswith(("Automatic", "Joins during"))}
    lookup_campaign = {"creature-campaign": "eirika", "trial-maps": "story"}.get(campaign, campaign)
    ids = set(AUTO.get(game, {}).get(lookup_campaign, "").split())
    if game == "fe7" and result.include_lyn:
        ids.update(AUTO["fe7"]["lyn"].split())
    return ids


def annotate(result, options, retainers=()):
    required_ids = {chapter.id for chapter in result.required_chapters}
    rows = []
    for row in result.chapter_coverage:
        chapter = row.chapter
        exempt = is_exempt(result.game_id, chapter)
        required = map_required(result.game_id, chapter, options, required_ids)
        reason = "exempt" if exempt else "prerequisite" if chapter.id in required_ids else (
            "story" if not chapter.optional or chapter.campaign in ("trial-maps", "creature-campaign") else "optional")
        rows.append(replace(row, coverage_required=required, coverage_reason=reason,
                            scripted_free_character_ids=SCRIPTED_FREE.get(result.game_id, {}).get(chapter.id, ())))
    feasible = all(row.covered for row in rows if row.coverage_required)
    # Radiant Dawn's joint allocation and Valentia's Thabes leader check
    # cannot be inferred from the individual map reports.
    if result.game_id not in ("fe16", "fe17", "fe18") and result.coverage_feasible is not None:
        feasible = result.coverage_feasible
    result = replace(result, chapter_coverage=tuple(rows), coverage_feasible=feasible, retainer_ids=tuple(retainers))
    return replace(result, eligible_support_partners=support_partners(result))


def support_required_ids(result, options):
    exempt = automatic_ids(result) | {c.id for c in result.characters if c.is_lord or c.free}
    if result.game_id == "fe14":
        from ..games.fe14.data import ROYALS
        if options.lord_scope == "royals":
            exempt.update(ROYALS)
        elif options.lord_scope == "protagonists":
            exempt.add("azura")
    return tuple(sorted(unit for unit, _ in result.eligible_support_partners if unit not in exempt))


def family_supports_feasible(result, marriages, complete, validate_partial):
    """Find a single compatible marriage plan for every required partner."""
    required = set(result.required_support_character_ids)
    if not required:
        return True
    partners = dict(result.eligible_support_partners)
    alternatives = defaultdict(set)
    for support in result.supports:
        a, b = support.character_ids
        if b not in partners.get(a, ()):
            continue
        conditions = [frozenset(tuple(sorted(pair)) for pair in condition)
                      for condition in getattr(support, "family_conditions", ())]
        if getattr(support, "ordinary_support", True):
            conditions.append(frozenset())
        for unit in required & {a, b}:
            alternatives[unit].update(conditions)
    fixed = frozenset(tuple(sorted(pair)) for pair in marriages)
    if any(not alternatives[unit] for unit in required):
        return False
    if complete:
        return all(any(condition <= fixed for condition in alternatives[unit]) for unit in required)
    # Ordinary relationships need no marriage binding. Try constrained
    # units first and memoize the union of required pair choices.
    remaining = tuple(sorted((unit for unit in required if frozenset() not in alternatives[unit]),
                             key=lambda unit: (len(alternatives[unit]), unit)))
    failed = set()

    def search(index, bindings):
        if index == len(remaining):
            return True
        state = (index, bindings)
        if state in failed:
            return False
        for condition in sorted(alternatives[remaining[index]], key=lambda group: tuple(sorted(group))):
            merged = bindings | condition
            if (merged == bindings or validate_partial(tuple(sorted(merged)))) and search(index + 1, merged):
                return True
        failed.add(state)
        return False

    return search(0, fixed)


def unsupported_recruits(result, options):
    required = support_required_ids(result, options)
    partners = dict(result.eligible_support_partners)
    missing = tuple(unit for unit in required if not partners[unit])
    if missing or result.game_id not in ("fe13", "fe14") or not required:
        return missing
    marked = replace(result, required_support_character_ids=required)
    unmarked = replace(marked, required_support_character_ids=())
    if result.game_id == "fe13":
        from ..games.fe13.drafting import validate_awakening_marriages
        validate = lambda pairs: bool(validate_awakening_marriages(unmarked, pairs, complete=False))
        marriages = result.awakening.required_marriages
    else:
        from ..games.fe14.drafting import validate_fates_relationships
        validate = lambda pairs: bool(validate_fates_relationships(unmarked, pairs, complete=False))
        marriages = result.fates.required_marriages
    if family_supports_feasible(marked, marriages, False, validate):
        return ()
    ordinary = {unit for support in result.supports if support.ordinary_support for unit in support.character_ids}
    return tuple(unit for unit in required if unit not in ordinary)
