from ...models import Game
from .classes import CLASSES, CLASS_PROFILES
from .data import CHAPTERS, build_characters
from .supports import catalog_supports


SUPPORTS = catalog_supports()
FE13 = Game("fe13", "Fire Emblem: Awakening", ("story",), build_characters(SUPPORTS),
            CHAPTERS, SUPPORTS, support_campaigns=("story",), classes=CLASSES,
            class_profiles=CLASS_PROFILES)
