from enum import StrEnum


class Rollout(StrEnum):
    """Who gets a flag that is on"""

    EVERYONE = "everyone"
    PERCENTAGE = "percentage"
    """A part of the people, and the ones who were chosen"""
    USERS = "users"
    """Only the ones who were chosen"""


class Reason(StrEnum):
    """The names are the ones of OpenFeature, besides EXCLUDED"""

    DISABLED = "DISABLED"
    """Off for everyone"""
    EXCLUDED = "EXCLUDED"
    """On, but this person was taken out"""
    STATIC = "STATIC"
    """On for everyone"""
    TARGETING_MATCH = "TARGETING_MATCH"
    """On, because this person was chosen"""
    SPLIT = "SPLIT"
    """On, because this person is inside the percentage"""
    DEFAULT = "DEFAULT"
    """On for others, and not for this person"""

    @property
    def is_on(self) -> bool:
        return self in (Reason.STATIC, Reason.TARGETING_MATCH, Reason.SPLIT)
