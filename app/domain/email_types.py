from enum import Enum


class EmailCategory(str, Enum):
    IMPORTANT = "important"
    USELESS = "useless"
    REVIEW = "review"
