"""Three Houses native roster and route-specific recruitment data."""

STORY_CAMPAIGNS = ("crimson-flower", "silver-snow", "azure-moon", "verdant-wind")
CINDERED = "cindered-shadows"
CAMPAIGNS = STORY_CAMPAIGNS + (CINDERED,)
CF, SS, AM, VW = STORY_CAMPAIGNS
HOUSE_LEADERS = {CF: "edelgard", SS: "edelgard", AM: "dimitri", VW: "claude"}
REQUIRED_LORDS = {CF: ("byleth", "edelgard"), SS: ("byleth", "seteth"),
                  AM: ("byleth", "dimitri"), VW: ("byleth", "claude"),
                  CINDERED: ("byleth", "edelgard", "dimitri", "claude", "yuri")}
HOUSES = {
    "edelgard": ("edelgard", "hubert", "ferdinand", "linhardt", "caspar", "bernadetta", "dorothea", "petra"),
    "dimitri": ("dimitri", "dedue", "felix", "ashe", "sylvain", "mercedes", "annette", "ingrid"),
    "claude": ("claude", "lorenz", "raphael", "ignatz", "lysithea", "marianne", "hilda", "leonie"),
}
HOUSE_BY_UNIT = {unit: leader for leader, units in HOUSES.items() for unit in units}
WOLVES = {"constance": 2, "balthus": 4, "hapi": 5, "yuri": 6}
CINDERED_INITIAL = ("byleth", "edelgard", "dimitri", "claude", "linhardt", "ashe", "hilda")
CINDERED_ROSTER = CINDERED_INITIAL + tuple(WOLVES)
FACULTY = {"catherine": (4, 15), "cyril": (5, 10), "shamir": (6, 15),
           "hanneman": (8, 15), "manuela": (8, 15), "alois": (11, 15)}
UNIT_IDS = ("byleth",) + tuple(HOUSE_BY_UNIT) + ("seteth", "flayn", "manuela", "hanneman", "catherine",
    "shamir", "alois", "gilbert", "cyril", "jeritza", "anna", "yuri", "balthus", "constance", "hapi")
FEMALE = {"edelgard", "bernadetta", "dorothea", "petra", "mercedes", "annette", "ingrid", "lysithea",
          "marianne", "hilda", "leonie", "flayn", "manuela", "catherine", "shamir", "anna", "constance", "hapi"}
NOBLES = {"edelgard", "hubert", "ferdinand", "linhardt", "caspar", "bernadetta", "dimitri", "felix",
          "sylvain", "annette", "ingrid", "claude", "lorenz", "lysithea", "marianne", "hilda", "balthus", "constance"}
STARTING_CLASSES = {**{unit: "noble" if unit in NOBLES else "commoner" for unit in UNIT_IDS},
    "seteth": "wyvern-rider", "flayn": "priest", "manuela": "priest", "hanneman": "mage",
    "catherine": "swordmaster", "shamir": "sniper", "alois": "warrior", "gilbert": "fortress-knight",
    "jeritza": "death-knight", "anna": "myrmidon"}

# Out-of-house students join at beginner tier in Chapters 3–5 and
# intermediate tier from Chapter 6. Chapter 2 uses their original class.
AUTO_CLASSES = {
    "ferdinand": ("soldier", "cavalier"), "linhardt": ("monk", "priest"), "caspar": ("fighter", "brigand"),
    "bernadetta": ("fighter", "archer"), "dorothea": ("monk", "mage"), "petra": ("myrmidon", "thief"),
    "felix": ("myrmidon", "mercenary"), "ashe": ("fighter", "archer"), "sylvain": ("soldier", "cavalier"),
    "mercedes": ("monk", "priest"), "annette": ("monk", "mage"), "ingrid": ("soldier", "pegasus-knight"),
    "lorenz": ("soldier", "cavalier"), "raphael": ("fighter", "brawler"), "ignatz": ("fighter", "archer"),
    "lysithea": ("monk", "mage"), "marianne": ("monk", "priest"), "hilda": ("fighter", "brigand"),
    "leonie": ("soldier", "cavalier"), "yuri": ("myrmidon", "thief"), "balthus": ("fighter", "brawler"),
    "constance": ("monk", "mage"), "hapi": ("monk", "mage"), "anna": ("myrmidon", "thief"),
}

# Base requirements, before support-based discounts.
STUDENT_RECRUITMENT = {
    "ferdinand": ("dexterity", 10, "heavy-armor", "C"), "linhardt": ("magic", 10, "reason", "C"),
    "caspar": ("strength", 10, "brawling", "C"), "bernadetta": ("strength", 20, "bow", "C"),
    "dorothea": ("charm", 25, "authority", "B"), "petra": ("dexterity", 10, "riding", "C"),
    "felix": ("speed", 15, "sword", "B+"), "ashe": ("charm", 15, "lance", "C"),
    "sylvain": ("charm", 25, "reason", "C"), "mercedes": ("magic", 15, "bow", "C"),
    "annette": ("magic", 10, "faith", "B"), "ingrid": ("dexterity", 15, "flying", "D"),
    "lorenz": ("charm", 20, "reason", "C"), "raphael": ("strength", 20, "heavy-armor", "C"),
    "ignatz": ("dexterity", 10, "authority", "B"), "lysithea": ("magic", 15, "faith", "B"),
    "marianne": ("magic", 10, "riding", "C"), "hilda": ("charm", 30, "axe", "C"),
    "leonie": ("strength", 15, "lance", "C"),
}
EXCLUSIVE = {"edelgard": (CF,), "hubert": (CF,), "dimitri": (AM,), "dedue": (AM,),
             "claude": (VW,), "gilbert": (AM,), "jeritza": (CF,),
             "seteth": (SS, AM, VW), "flayn": (SS, AM, VW), "catherine": (SS, AM, VW),
             "cyril": (SS, AM, VW), "hilda": (SS, AM, VW)}

# Mission titles, using chapter number as the index in each phase.
ACADEMY_MAPS = ("A Skirmish at Dawn", "Rivalry of the Houses", "Red Canyon Dominance", "The Magdred Ambush",
    "Assault at the Rite of Rebirth", "The Gautier Inheritance", "The Underground Chamber",
    "Battle of the Eagle and Lion", "The Remire Calamity", "Salvation at the Chapel",
    "The Sealed Forest Snare", "Conflict in the Holy Tomb", "The Battle of Garreg Mach")
WAR_MAPS = {
    CF: ("The Great Bridge Coup", "Capturing Derdriu", "Protecting Garreg Mach", "The Siege of Arianrhod",
         "Combat at Tailtean Plains", "The Fight for Fhirdiad"),
    SS: ("Hunting by Daybreak", "Protecting Garreg Mach", "Ambush at Ailell", "The Great Bridge Coup",
         "Taking Fort Merceus", "The Enbarr Infiltration", "Confrontation at the Palace",
         "Stand Strong at Shambhala", "The Final Battle"),
    AM: ("Hunting by Daybreak", "Protecting Garreg Mach", "Ambush at Ailell", "The Great Bridge Coup",
         "To War at Gronder", "Reclaiming the Capital", "Saving Derdriu", "Taking Fort Merceus",
         "Assault on Enbarr", "Clash at the Imperial Capital"),
    VW: ("Hunting by Daybreak", "Protecting Garreg Mach", "Ambush at Ailell", "The Great Bridge Coup",
         "To War at Gronder", "Taking Fort Merceus", "The Enbarr Infiltration", "Confrontation at the Palace",
         "Stand Strong at Shambhala", "For the Freedom of Fódlan"),
}
CINDERED_MAPS = ("A Skirmish in Abyss", "Ambush in the Arena", "Search for the Chalice", "A Harrowing Escape",
                 "Besieged in the Chapel Ruins", "The Rite of Rising", "A Beast in the Cathedral")

# Each row is an independently available window. Before the war, either of
# the listed focus recruits may unlock a paired paralogue. Afterward both must
# be recruited. A separate prerequisite captures additional story conditions.
PARALOGUES = (
    ("tales-of-the-red-canyon", "Tales of the Red Canyon", STORY_CAMPAIGNS, 8, 10, (), False, ""),
    ("war-for-the-weak", "War for the Weak", (AM,), 6, 11, ("dedue",), False, "Dedue must survive"),
    ("true-chivalry", "True Chivalry", STORY_CAMPAIGNS, 8, 11, ("felix",), False, ""),
    ("falling-short-of-heaven", "Falling Short of Heaven", STORY_CAMPAIGNS, 9, 11, ("ashe", "catherine"), True, "Both must be alive"),
    ("the-forgotten", "The Forgotten", STORY_CAMPAIGNS, 7, 11, ("sylvain",), False, ""),
    ("rumored-nuptials", "Rumored Nuptials", STORY_CAMPAIGNS, 7, 11, ("dorothea", "ingrid"), True, "Both must be alive"),
    ("land-of-the-golden-deer", "Land of the Golden Deer", STORY_CAMPAIGNS, 7, 11, ("lorenz",), False, ""),
    ("death-toll", "Death Toll", STORY_CAMPAIGNS, 8, 11, ("raphael", "ignatz"), True, "Both must be alive"),
    ("dividing-the-world", "Dividing the World", (AM, VW), 10, 12, ("hilda",), False, "Cyril must be alive even if unrecruited"),
    ("dividing-the-world", "Dividing the World", (SS,), 12, 12, ("hilda",), False, "Cyril must be alive even if unrecruited"),
    ("dividing-the-world-war", "Dividing the World", (SS, AM, VW), 13, 18, ("hilda", "cyril"), False, ""),
    ("an-ocean-view", "An Ocean View", STORY_CAMPAIGNS, 9, 11, ("flayn",), False, "Seteth must be alive"),
    ("oil-and-water", "Oil and Water", STORY_CAMPAIGNS, 8, 11, ("hanneman", "manuela"), True, "Both must be alive"),
    ("sword-and-shield-of-seiros", "Sword and Shield of Seiros", STORY_CAMPAIGNS, 7, 11, ("alois", "shamir"), True, "Both must be alive"),
    ("a-cursed-relic", "A Cursed Relic", STORY_CAMPAIGNS, 8, 11, ("yuri", "constance"), True, "Both must be alive"),
    ("black-market-scheme", "Black Market Scheme", STORY_CAMPAIGNS, 7, 11, ("balthus", "hapi"), True, "Both must be alive"),
    ("the-secret-merchant", "The Secret Merchant", (AM, VW), 9, 11, ("anna",), False, ""),
    ("the-secret-merchant", "The Secret Merchant", (CF,), 13, 17, ("anna",), False, "Jeritza joins if alive"),
    ("eternal-guardian", "Eternal Guardian", (SS,), 16, 18, (), False, "Byleth and Rhea C support"),
    ("eternal-guardian", "Eternal Guardian", (VW,), 16, 19, (), False, "Byleth and Rhea C support"),
    ("eternal-guardian", "Eternal Guardian", (AM,), 16, 21, (), False, "Byleth and Rhea C support"),
    ("the-silver-maiden", "The Silver Maiden", (AM,), 19, 21, ("dimitri",), False, ""),
    ("insurmountable", "Insurmountable", (CF,), 15, 17, ("edelgard",), False, ""),
    ("the-sleeping-sand-legend", "The Sleeping Sand Legend", (VW,), 17, 21, ("claude",), False, ""),
    ("the-face-beneath", "The Face Beneath", (SS,), 15, 16, ("mercedes", "caspar"), False, ""),
    ("the-face-beneath", "The Face Beneath", (VW,), 15, 17, ("mercedes", "caspar"), False, ""),
    ("the-face-beneath", "The Face Beneath", (AM,), 15, 19, ("mercedes", "caspar"), False, ""),
    ("weathervanes-of-fodlan", "Weathervanes of Fódlan", (AM,), 14, 18, ("annette", "gilbert"), False, "Annette and Gilbert C support"),
    ("darkness-beneath-the-earth", "Darkness Beneath the Earth", (CF,), 15, 17, ("hubert",), False, ""),
    ("retribution", "Retribution", (SS,), 17, 20, ("ferdinand", "lysithea"), False, ""),
    ("retribution", "Retribution", (AM, VW), 17, 21, ("ferdinand", "lysithea"), False, ""),
    ("legend-of-the-lake", "Legend of the Lake", (CF,), 15, 17, ("leonie", "linhardt"), False, "Spare Seteth and Flayn in Chapter 15"),
    ("legend-of-the-lake", "Legend of the Lake", (SS, AM), 15, 21, ("leonie", "linhardt"), False, ""),
    ("legend-of-the-lake", "Legend of the Lake", (VW,), 15, 22, ("leonie", "linhardt"), False, ""),
    ("foreign-land-and-sky", "Foreign Land and Sky", (CF, SS), 15, 17, ("petra", "bernadetta"), False, ""),
    ("foreign-land-and-sky", "Foreign Land and Sky", (AM, VW), 15, 18, ("petra", "bernadetta"), False, ""),
    ("forgotten-hero", "Forgotten Hero", (CF,), 15, 17, ("marianne",), False, "Byleth and Marianne C support"),
    ("forgotten-hero", "Forgotten Hero", (SS, AM), 15, 21, ("marianne",), False, "Byleth and Marianne C support"),
    ("forgotten-hero", "Forgotten Hero", (VW,), 15, 22, ("marianne",), False, "Byleth and Marianne C support"),
)
