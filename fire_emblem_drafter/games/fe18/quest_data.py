"""Additional documented prerequisites and paralogue date windows.

https://yuphastemple.com/guides/?guide=paralogues
https://annasnotebook.net/en/route/quests/
"""
# Acceptance window(s), followed by the last playable day. Dates are month-day.
PARALOGUE_WINDOWS = {
    "para-bertrand": {"cai": (("09-17", "09-25"),), "dietrich": (("09-17", "09-17"),),
                       "theodora": (("09-17", "09-25"),)},
    "para-talimun": {route: (("09-17", "09-19" if route == "dietrich" else "09-22"), ("10-01", "10-10"))
                     for route in ("cai", "dietrich", "theodora")},
    "para-anna": {route: (("09-29" if route == "dietrich" else "09-24", "10-05"),)
                  for route in ("cai", "dietrich", "theodora")},
    "para-anatolia": {"dietrich": (("10-05", "10-14"),), "leda": (("10-05", "10-13"),)},
    "para-orchel": {route: (("10-18", end),) for route, end in
                    (("cai", "10-20"), ("dietrich", "10-25"), ("theodora", "10-23"), ("leda", "10-25"))},
    "para-leda": {route: (("09-02", "09-08"),) for route in ("dietrich", "theodora")},
    "para-theodora": {"dietrich": (("09-03", "09-12"),)},
    "para-cai": {route: (("10-16", "10-22"),) for route in ("dietrich", "theodora", "leda")},
    "para-dietrich": {"theodora": (("10-16", "10-23"),), "leda": (("10-16", "10-29"),)},
}
PLAY_DEADLINES = {
    "para-talimun": {route: "10-12" for route in ("cai", "dietrich", "theodora")},
    "para-anatolia": {"dietrich": "10-17", "leda": "10-17"},
    "para-orchel": {"cai": "10-21", "dietrich": "10-27", "theodora": "10-24", "leda": "10-27"},
    "para-leda": {"dietrich": "09-09", "theodora": "09-09"},
    "para-theodora": {"dietrich": "09-15"},
    "para-cai": {route: "10-23" for route in ("dietrich", "theodora", "leda")},
    "para-dietrich": {"theodora": "10-24", "leda": "11-01"},
}
PREREQUISITES = {"q-074": ("q-073",), "q-075": ("q-074",), "q-036": ("q-035",),
                 "q-054": ("q-042",), "q-058": ("q-057",), "q-059": ("q-058",), "q-064": ("q-062",),
                 "q-077": ("q-076",), "q-078": ("q-077",), "q-089": ("q-079",),
                 "q-090": ("q-081",), "q-091": ("q-080",)}
# Shared material deliveries in Salvation. The temple restoration and dungeon
# acquisition details still need to be confirmed in play.
DELIVERIES = {"q-080": (("building-materials", 3),), "q-081": (("building-materials", 2),),
              "q-082": (("building-materials", 7),), "q-083": (("hakuren", 2),),
              "q-084": (("dagdan-aegis", 1),), "q-085": (("golden-helm", 1),),
              "q-087": (("desert-sunstone", 1),), "q-088": (("sandalwood", 1),),
              "q-089": (("angelica", 5),), "q-090": (("building-materials", 5),),
              "q-091": (("building-materials", 20),)}


def completion_deadline(quest, route, fallback):
    date = PLAY_DEADLINES.get(quest, {}).get(route)
    return "1449-" + date if date else fallback

RELIEF_REWARDS = {q: 100 for q in ("q-079", "q-080", "q-081", "q-082", "q-084", "q-085", "q-086", "q-087", "q-088", "q-089", "q-090", "q-091")}
RELIEF_REWARDS["q-083"] = 50

# Minimum number of other Flame Lord Part I clears before these quests appear.
CLEAR_REQUIREMENTS = {q: 1 for q in ("q-013", "q-014", "q-021", "q-022", "q-027", "q-035", "q-040", "q-048", "q-058")}
CLEAR_REQUIREMENTS.update({q: 2 for q in ("q-015", "q-023", "q-028", "q-036", "q-041", "q-042", "q-049", "q-059")})
NEGOTIATION_QUESTS = {"olympia": {"q-073", "q-074", "q-075"}, "jester": {"q-076", "q-077", "q-078"}}

# Temple restorations consume a material and require four turns of construction.
# The class request is undertaken only after restoration is complete.
TEMPLE_RESTORATIONS = {
    "q-084": (("Jurah's Temple", "jyoppa"),),
    "q-085": (("Mars's Temple", "lazanibata"),),
    "q-086": (("Smyrnos's Temple", "almamet"), ("Jurah's Temple", "jyoppa")),
    "q-087": (("Credna's Temple", "lightstar"),),
    "q-088": (("Kalla's Temple", "dakka-monja"),),
    "q-089": (("Aurora's Temple", "blue-ginji"),),
}
