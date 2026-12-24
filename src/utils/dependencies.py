from typing import Annotated

from fastapi import Depends, Header, Request

from src.config.env import Config
from src.config.projects import Project, find_project
from src.exceptions.http_exceptions import CredentialsException
from src.utils.rate_limits import REQUESTS, WRONG_KEYS, address_of


def project_dependency(
    request: Request, api_key: str = Header("", alias="API-KEY")
) -> Project:
    """
    Everything a request can read or change is of the project that has its key. There is no
    other way to say which project it is.
    """
    project = find_project(Config.PROJECTS, api_key)
    if not project:
        WRONG_KEYS.consume(address_of(request))
        raise CredentialsException()
    REQUESTS.consume(project.id)
    return project


CurrentProject = Annotated[Project, Depends(project_dependency)]
