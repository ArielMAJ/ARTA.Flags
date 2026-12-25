"""Who takes care of all the projects, and what a project can't do."""

from uuid import uuid4

import pytest

from src.config.env import Config
from src.config.projects import hash_key, read_admin_keys
from tests.conftest import KEY

pytestmark = pytest.mark.anyio


@pytest.fixture
def root(client, monkeypatch):
    monkeypatch.setattr(Config, "ADMIN_KEYS_SHA256", (hash_key("root"),))

    async def ask(method, path, project="", key="root", **json):
        headers = {"API-KEY": key, **({"X-PROJECT": project} if project else {})}
        body = {"json": json} if json else {}
        return await client.request(method, path, headers=headers, **body)

    return ask


def name():
    return f"app-{uuid4().hex[:12]}"


ON = {"enabled": True, "changed_by": "Ada"}


async def test_a_new_project_works_at_once(root):
    slug = name()
    made = await root("POST", "/projects", id=slug, by="Ada")
    assert made.status_code == 201
    key = made.json()["key"]
    assert (await root("GET", "/flags", key=key)).json() == []
    await root("PUT", "/flags/emails", slug, **ON)
    [flag] = (await root("GET", "/flags", key=key)).json()
    assert (flag["key"], flag["changed_by"]) == ("emails", "Ada")
    projects = {one["id"]: one for one in (await root("GET", "/projects")).json()}
    mine = projects[slug]
    assert (mine["flags"], mine["on"], mine["in_settings"]) == (1, 1, False)
    assert "key" not in mine["keys"][0]
    assert (projects["app"]["flags"], projects["app"]["in_settings"]) == (0, True)


async def test_the_same_id_twice(root):
    slug = name()
    await root("POST", "/projects", id=slug, by="Ada")
    for taken in (slug, "app"):
        again = await root("POST", "/projects", id=taken, by="Ada")
        assert again.status_code == 409
    for wrong in ("", "Ana", "a b", "a" * 41, "../x"):
        refused = await root("POST", "/projects", id=wrong, by="Ada")
        assert refused.status_code == 422


async def test_changing_a_key_without_stopping(root):
    slug = name()
    old = (await root("POST", "/projects", id=slug, by="Ada")).json()
    new = (await root("POST", f"/projects/{slug}/keys", by="Ada")).json()
    path = f"/projects/{slug}/keys/{old['id']}/revoke"
    assert (await root("GET", "/flags", key=old["key"])).status_code == 200
    assert (await root("POST", path, by="Ada")).status_code == 204
    assert (await root("GET", "/flags", key=old["key"])).status_code == 401
    assert (await root("GET", "/flags", key=new["key"])).status_code == 200
    assert (await root("POST", path, by="Ada")).status_code == 404
    # The key of one can't be taken with the name of another
    other = f"/projects/app/keys/{new['id']}/revoke"
    assert (await root("POST", other, by="Ada")).status_code == 404


async def test_a_project_can_not_do_what_is_of_the_admin(root):
    for wrong in (KEY, "wrong", ""):
        assert (await root("GET", "/projects", key=wrong)).status_code == 401
        made = await root("POST", "/projects", key=wrong, id=name(), by="Ada")
        assert made.status_code == 401
    # Asking for another project changes nothing: it is still itself
    await root("PUT", "/flags/emails", "other", key=KEY, **ON)
    assert len((await root("GET", "/flags", "app")).json()) == 1
    assert (await root("GET", "/flags", "other")).json() == []


async def test_the_admin_has_to_say_which_project(root):
    for project in ("", "nobody", "../x"):
        assert (await root("GET", "/flags", project)).status_code == 404


def test_the_admin_keys_are_only_hashes():
    assert read_admin_keys("") == ()
    assert read_admin_keys(f"{'a' * 64}, {'b' * 64}") == ("a" * 64, "b" * 64)
    with pytest.raises(ValueError) as error:
        read_admin_keys("my-secret")
    assert "my-secret" not in str(error.value)
