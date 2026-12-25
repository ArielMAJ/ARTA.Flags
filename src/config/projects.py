"""
The projects that have flags here, each one with its keys. The ones that aren't
in the settings were registered by who takes care of all of them.
"""

import secrets
from hashlib import sha256
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

KeyHash = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class Project(BaseModel):
    # So that a key written in the wrong place isn't shown in the error
    model_config = ConfigDict(hide_input_in_errors=True, extra="forbid")

    id: Annotated[str, Field(pattern=r"^[a-z0-9-]{1,40}$")]
    """Separates the flags of each project. Changing it begins again from zero."""
    keys_sha256: Annotated[list[KeyHash], Field(max_length=5)] = []
    """
    Only what is needed to recognize the keys, which can't be read from here. More than
    one is for changing a key without stopping the project.
    """


def hash_key(key: str) -> str:
    """Enough for keys that are long and random, as `new_key` makes them."""
    return sha256(key.encode()).hexdigest()


def new_key() -> str:
    return f"flags_{secrets.token_urlsafe(32)}"


def find_project(projects: list[Project], key: str) -> Project | None:
    """The project that has this key."""
    hashed = hash_key(key)
    found = None
    # Always all of them, so the time it takes says nothing
    for project in projects:
        for known in project.keys_sha256:
            if secrets.compare_digest(hashed, known):
                found = project
    return found


def read_projects(text: str) -> list[Project]:
    if not text.strip():
        return []
    try:
        projects = TypeAdapter(list[Project]).validate_json(text)
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(map(str, problem['loc']))}: {problem['msg']}"
            for problem in error.errors(include_input=False, include_url=False)
        )
        # Without the original, which has what was written
        raise ValueError(f"PROJECTS is wrong. {problems}") from None
    if any(not project.keys_sha256 for project in projects):
        raise ValueError("PROJECTS is wrong. One has no keys_sha256")
    ids = [project.id for project in projects]
    keys = [key for project in projects for key in project.keys_sha256]
    for name, values in (("id", ids), ("key", keys)):
        if len(set(values)) != len(values):
            raise ValueError(f"PROJECTS is wrong. The same {name} is there twice")
    return projects


def read_admin_keys(text: str) -> tuple[str, ...]:
    """The hashes, with commas between them."""
    hashes = tuple(part.strip() for part in text.split(",") if part.strip())
    try:
        TypeAdapter(tuple[KeyHash, ...]).validate_python(hashes)
    except ValidationError:
        # Without the original, which could be a key in the wrong place
        raise ValueError("ADMIN_KEYS_SHA256 is wrong. Use the hashes") from None
    return hashes


if __name__ == "__main__":
    # `make key`
    key = new_key()
    print(f"Key, only for the project:   {key}")
    print(f"For keys_sha256 in PROJECTS: {hash_key(key)}")
