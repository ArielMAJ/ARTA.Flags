from datetime import datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from src.utils.enums import Rollout

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]
Users = Annotated[
    list[Name],
    Field(max_length=500),
    AfterValidator(lambda users: sorted(set(users))),
]


class FlagRules(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    enabled: Annotated[bool, Field(strict=True)]
    """Off is off for everyone, whatever the rest says"""
    rollout: Rollout = Rollout.EVERYONE
    percentage: Annotated[int, Field(ge=0, le=100)] = 0
    """Only for the rollout "percentage", but kept with the others"""
    users: Users = []
    """Always get it, with the rollouts "percentage" and "users\""""
    excluded_users: Users = []
    """Never get it, with any rollout"""


class FlagChange(FlagRules):
    model_config = ConfigDict(extra="forbid")

    changed_by: Name
    """Who asked for it, as the project wants to show it"""

    @model_validator(mode="after")
    def refuse_who_is_in_both(self) -> "FlagChange":
        if set(self.users) & set(self.excluded_users):
            raise ValueError("Someone is in users and in excluded_users")
        return self


class FlagState(FlagRules):
    key: str
    changed_by: str
    changed_at: datetime
    """In UTC"""
