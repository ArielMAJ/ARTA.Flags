"""Tests need a migrated Postgres database: `make up-database migrate test`."""

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import NullPool, delete
from sqlalchemy.ext.asyncio import create_async_engine

from src.app import get_app
from src.config.env import Config
from src.config.projects import Project, hash_key
from src.database.models.flag_change_model import FlagChangeModel
from src.utils import rate_limits

KEY = "k" * 32
OTHER_KEY = "o" * 32


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    projects = [
        Project(id="app", keys_sha256=[hash_key(KEY)]),
        Project(id="other", keys_sha256=[hash_key(OTHER_KEY)]),
    ]
    monkeypatch.setattr(Config, "PROJECTS", projects)
    monkeypatch.setattr(rate_limits.REQUESTS, "_windows", {})
    monkeypatch.setattr(rate_limits.WRONG_KEYS, "_windows", {})


@pytest.fixture(scope="session")
async def app():
    """One for all the tests, as each app connects to the database by itself."""
    return get_app()


@pytest.fixture
async def client(app):
    engine = create_async_engine(Config.DATABASE.DB_URL, poolclass=NullPool)
    async with engine.begin() as connection:
        await connection.execute(delete(FlagChangeModel))
    await engine.dispose()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"API-KEY": KEY},
    ) as client:
        yield client
