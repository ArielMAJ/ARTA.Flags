import asyncio
from datetime import datetime

import pytest
from sqlalchemy import NullPool, insert, text
from sqlalchemy.ext.asyncio import create_async_engine

from src.config.env import Config
from src.database.models.flag_change_model import FlagChangeModel
from tests.conftest import OTHER_KEY

pytestmark = pytest.mark.anyio


async def change(client, enabled, who="Ana", key="emails", rules={}, **options):
    body = {"enabled": enabled, "changed_by": who, **rules}
    return await client.put(f"/flags/{key}", json=body, **options)


async def is_on(client, user=None, **options) -> dict[str, bool]:
    body = {"context": {"targetingKey": user} if user else {}}
    answer = await client.post("/ofrep/v1/evaluate/flags", json=body, **options)
    return {flag["key"]: flag["value"] for flag in answer.json()["flags"]}


async def test_a_flag_is_turned_on_and_off(client):
    assert (await client.get("/flags")).json() == []

    on = (await change(client, True)).json()
    assert (on["key"], on["enabled"], on["changed_by"]) == ("emails", True, "Ana")
    assert datetime.fromisoformat(on["changed_at"]).tzinfo

    await change(client, True, key="another")
    await change(client, False, who="Bruno")
    states = {flag["key"]: flag for flag in (await client.get("/flags")).json()}
    assert states["emails"]["enabled"] is False
    assert states["another"]["enabled"] is True

    changes = (await client.get("/flags/emails/changes")).json()
    assert [(c["enabled"], c["changed_by"]) for c in changes] == [
        (False, "Bruno"),
        (True, "Ana"),
    ]


async def test_repeating_a_change_does_nothing(client):
    answers = await asyncio.gather(
        *(change(client, True, who=f"Person {n}") for n in range(10))
    )
    assert {answer.status_code for answer in answers} == {200}
    assert len({answer.json()["changed_by"] for answer in answers}) == 1
    assert len((await client.get("/flags/emails/changes")).json()) == 1


async def test_a_flag_for_some_people(client):
    rules = {"rollout": "users", "users": ["bia", "ana", "bia"]}
    assert (await change(client, True, rules=rules)).json()["users"] == ["ana", "bia"]
    assert await is_on(client, "ana") == {"emails": True}
    assert await is_on(client, "caio") == {"emails": False}
    assert await is_on(client) == {"emails": False}

    rules = {"rollout": "percentage", "percentage": 100, "excluded_users": ["ana"]}
    await change(client, True, rules=rules)
    assert await is_on(client, "ana") == {"emails": False}
    assert await is_on(client, "caio") == {"emails": True}
    await change(client, False, rules=rules)
    assert await is_on(client, "caio") == {"emails": False}
    # The history says how it was each time
    changes = (await client.get("/flags/emails/changes")).json()
    assert [(c["enabled"], c["rollout"]) for c in changes] == [
        (False, "percentage"),
        (True, "percentage"),
        (True, "users"),
    ]


async def test_speaks_openfeature(client):
    await change(client, True)
    url = "/ofrep/v1/evaluate/flags"
    context = {"context": {"targetingKey": "ana", "country": "BR"}}
    found = await client.post(f"{url}/emails", json=context)
    assert found.json() == {
        "key": "emails",
        "value": True,
        "variant": "on",
        "reason": "STATIC",
    }
    missing = await client.post(f"{url}/other", json=context)
    assert missing.status_code == 404
    assert missing.json()["errorCode"] == "FLAG_NOT_FOUND"


async def test_projects_dont_see_each_other(client):
    await change(client, True)
    other = {"headers": {"API-KEY": OTHER_KEY}}
    assert (await client.get("/flags", **other)).json() == []
    assert (await client.get("/flags/emails/changes", **other)).json() == []
    assert await is_on(client, "ana", **other) == {}
    await change(client, False, **other)
    assert (await client.get("/flags")).json()[0]["enabled"] is True


async def test_a_deleted_flag_is_forgotten(client):
    other = {"headers": {"API-KEY": OTHER_KEY}}
    await change(client, True)
    await change(client, False)
    await change(client, True)
    await change(client, True, key="another")
    await change(client, True, **other)

    answer = await client.delete("/flags/emails")
    assert answer.status_code == 204
    assert [flag["key"] for flag in (await client.get("/flags")).json()] == ["another"]
    assert (await client.get("/flags/emails/changes")).json() == []
    assert await is_on(client, "ana") == {"another": True}
    # The same name in another project is another flag
    assert await is_on(client, "ana", **other) == {"emails": True}

    answer = await client.delete("/flags/emails")
    assert answer.status_code == 404
    await change(client, False)
    assert len((await client.get("/flags/emails/changes")).json()) == 1


async def test_deleting_waits_for_a_change_being_saved(client):
    await change(client, False)
    engine = create_async_engine(Config.DATABASE.DB_URL, poolclass=NullPool)
    async with engine.begin() as another:
        await another.execute(
            text("SELECT pg_advisory_xact_lock(hashtext('app/emails'))")
        )
        await another.execute(
            insert(FlagChangeModel).values(
                project="app",
                key="emails",
                enabled=True,
                rollout="everyone",
                percentage=0,
                users=[],
                excluded_users=[],
                changed_by="Bruno",
            )
        )
        deleting = asyncio.create_task(client.delete("/flags/emails"))
        done, _ = await asyncio.wait([deleting], timeout=0.5)
    await engine.dispose()
    answer = await deleting
    assert not done
    assert answer.status_code == 204
    # Without waiting, the one being saved would stay
    assert (await client.get("/flags/emails/changes")).json() == []


async def test_nobody_deletes_what_is_of_another(client):
    await change(client, True)
    other = {"headers": {"API-KEY": OTHER_KEY}}
    wrong = {"headers": {"API-KEY": "wrong"}}
    answer = await client.delete("/flags/emails", **other)
    assert answer.status_code == 404
    answer = await client.delete("/flags/emails", **wrong)
    assert answer.status_code == 401
    answer = await client.delete("/flags/Emails")
    assert answer.status_code == 422
    assert await is_on(client, "ana") == {"emails": True}


async def test_only_projects_with_a_key(client):
    wrong = {"headers": {"API-KEY": "wrong"}}
    assert (await client.get("/flags", **wrong)).status_code == 401
    assert (await change(client, True, **wrong)).status_code == 401
    evaluated = await client.post("/ofrep/v1/evaluate/flags", json={}, **wrong)
    assert evaluated.status_code == 401
    # Saying which project it is doesn't replace the key
    named = {"headers": {"API-KEY": "", "X-Project": "app"}}
    assert (await client.get("/flags?project=app", **named)).status_code == 401
    answers = [await client.get("/flags", **wrong) for _ in range(30)]
    assert answers[-1].status_code == 429
    assert (await client.get("/flags")).json() == []


@pytest.mark.parametrize("key", ["Emails", "1st", "a" * 61, "with space"])
async def test_refuses_strange_keys(client, key):
    assert (await change(client, True, key=key)).status_code == 422


@pytest.mark.parametrize(
    "body",
    [
        {"enabled": "yes", "changed_by": "Ana"},
        {"enabled": True},
        {"enabled": True, "changed_by": " "},
        {"enabled": True, "changed_by": "Ana", "percentage": 101},
        {"enabled": True, "changed_by": "Ana", "rollout": "nobody"},
        {
            "enabled": True,
            "changed_by": "Ana",
            "users": ["bia"],
            "excluded_users": ["bia"],
        },
    ],
)
async def test_refuses_strange_changes(client, body):
    assert (await client.put("/flags/emails", json=body)).status_code == 422
    assert (await client.get("/flags")).json() == []


async def test_refuses_large_bodies(client):
    large = await client.put("/flags/emails", content=b"x" * 600_000)
    assert large.status_code in (400, 413)

    async def endless():
        while True:
            yield b" " * 60_000

    assert (await client.put("/flags/emails", content=endless())).status_code in (
        400,
        413,
    )


async def test_the_largest_lists_fit(client):
    users = [f"{number:0>240}@example.com" for number in range(500)]
    others = [f"other-{number:0>240}@b.co" for number in range(500)]
    rules = {"users": users, "excluded_users": others}
    assert (await change(client, True, rules=rules)).status_code == 200


@pytest.mark.parametrize("path", ["/docs", "/openapi.json", "/redoc"])
async def test_shows_no_documentation_to_strangers(client, path):
    assert (await client.get(path, headers={"API-KEY": ""})).status_code == 404
