from typing import Annotated

from fastapi import APIRouter, Path

from src.exceptions.http_exceptions import NotFoundException
from src.schemas.flag_schema import FlagChange, FlagState
from src.services.flag_service import FlagService
from src.utils.dependencies import CurrentProject

router = APIRouter()

Key = Annotated[str, Path(pattern=r"^[a-z][a-z0-9-]{0,59}$")]


@router.get("/flags", response_model=list[FlagState])
async def get_flags(project: CurrentProject):
    """
    The flags that were changed at least once. The project knows which ones exist, and
    has to take the others as off.
    """
    return await FlagService.get_all(project.id)


@router.put("/flags/{key}", response_model=FlagState)
async def change_flag(project: CurrentProject, key: Key, change: FlagChange):
    """Replaces everything about a flag, which doesn't have to exist before."""
    return await FlagService.change(project.id, key, change)


@router.delete("/flags/{key}", status_code=204)
async def delete_flag(project: CurrentProject, key: Key) -> None:
    """Forgets a flag and its history, so it is off again."""
    if not await FlagService.delete(project.id, key):
        raise NotFoundException()


@router.get("/flags/{key}/changes", response_model=list[FlagState])
async def get_flag_changes(project: CurrentProject, key: Key):
    """How it was after each change, newest first."""
    return await FlagService.get_changes(project.id, key)
