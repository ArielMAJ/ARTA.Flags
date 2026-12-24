import pytest

from src.config.projects import find_project, hash_key, new_key, read_projects

KEY, SECOND, OTHER = new_key(), new_key(), new_key()


def test_finds_the_project_of_a_key():
    projects = read_projects(
        f'[{{"id": "app", "keys_sha256": ["{hash_key(KEY)}", "{hash_key(SECOND)}"]}},'
        f' {{"id": "other", "keys_sha256": ["{hash_key(OTHER)}"]}}]'
    )
    assert [find_project(projects, key).id for key in (KEY, SECOND, OTHER)] == [
        "app",
        "app",
        "other",
    ]
    # The hash isn't a key, so reading the settings gives access to nothing
    for wrong in ("", new_key(), hash_key(KEY), "app", "ç"):
        assert find_project(projects, wrong) is None


def test_without_projects_no_key_works():
    assert read_projects("") == []
    assert find_project([], "") is None


@pytest.mark.parametrize(
    "text",
    [
        '[{"id": "app", "keys_sha256": ["a-real-key"]}]',
        '[{"id": "app", "api_key": "a-real-key"}]',
        '[{"id": "app", "keys_sha256": []}]',
        f'[{{"id": "a", "keys_sha256": ["{hash_key(KEY)}"]}},'
        f' {{"id": "b", "keys_sha256": ["{hash_key(KEY)}"]}}]',
    ],
)
def test_says_what_is_wrong_without_the_key(text):
    with pytest.raises(ValueError) as error:
        read_projects(text)
    assert "a-real-key" not in str(error.value)
