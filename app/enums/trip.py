from enum import StrEnum


class Interest(StrEnum):
    NATURE = "nature"
    SEA = "sea"
    MOUNTAINS = "mountains"
    CULTURE = "culture"
    FOOD = "food"
    NIGHTLIFE = "nightlife"
    SHOPPING = "shopping"
    QUIET = "quiet"


class Currency(StrEnum):
    USD = "usd"
    EUR = "eur"
    GBP = "gbp"
