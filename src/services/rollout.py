"""Who a flag is on for."""

from hashlib import sha256
from typing import Protocol

from src.utils.enums import Reason, Rollout

STEPS = 10_000


class Rules(Protocol):
    enabled: bool
    rollout: Rollout
    percentage: int
    users: list[str]
    excluded_users: list[str]


def evaluate(project: str, key: str, rules: Rules, user: str | None) -> Reason:
    """
    Why the flag is on or off for someone. The most specific rule wins: turned off, then
    the people who never get it, then the ones who always do, then everyone else.
    """
    if not rules.enabled:
        return Reason.DISABLED
    if user is not None and user in rules.excluded_users:
        return Reason.EXCLUDED
    if rules.rollout == Rollout.EVERYONE:
        return Reason.STATIC
    if user is None:
        # Nobody to remember, so it could change at each request
        return Reason.DEFAULT
    if user in rules.users:
        return Reason.TARGETING_MATCH
    if rules.rollout == Rollout.PERCENTAGE and is_inside(
        project, key, rules.percentage, user
    ):
        return Reason.SPLIT
    return Reason.DEFAULT


def is_inside(project: str, key: str, percentage: int, user: str) -> bool:
    """
    Each person has a fixed place from 0 to 100 in each flag, and the ones below the
    percentage are inside. So a person always gets the same answer, raising the percentage
    only adds people, and it isn't always the same people who try everything first.
    """
    digest = sha256(f"{project}/{key}/{user}".encode()).digest()
    place = int.from_bytes(digest[:8]) % STEPS
    return place < percentage * STEPS // 100
