from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from src.schemas.flag_schema import Name

ProjectId = Annotated[str, Field(pattern=r"^[a-z0-9-]{1,40}$")]


class ByIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    by: Name
    """Who asked for it"""


class ProjectIn(ByIn):
    id: ProjectId


class KeyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_by: str
    created_at: datetime


class NewKeyOut(KeyOut):
    key: str
    """Only shown once"""


class ProjectOut(BaseModel):
    id: str
    in_settings: bool
    """Registered in `PROJECTS`. The keys that it has there can't be seen or taken here"""
    keys: list[KeyOut]
    flags: int
    """The ones that were changed at least once"""
    on: int
    """Of these, the ones that at least someone has"""
