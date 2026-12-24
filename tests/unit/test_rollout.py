from types import SimpleNamespace

import pytest

from src.services.rollout import evaluate, is_inside

PEOPLE = [f"person-{number}@example.com" for number in range(10_000)]


def inside(percentage, key="emails", project="app"):
    return {who for who in PEOPLE if is_inside(project, key, percentage, who)}


def test_the_percentage_is_right_and_only_adds_people():
    groups = [inside(percentage) for percentage in (0, 1, 10, 50, 100)]
    assert [len(group) for group in groups] == pytest.approx(
        [0, 100, 1000, 5000, 10_000], abs=200
    )
    assert groups[0] == set() and groups[-1] == set(PEOPLE)
    assert all(few < more for few, more in zip(groups, groups[1:]))


def test_each_flag_begins_with_other_people():
    for other in (inside(50, key="other"), inside(50, project="other")):
        # Two halves chosen on their own have a quarter in common
        assert len(inside(50) & other) == pytest.approx(2500, abs=200)


def test_the_places_never_change():
    """If this fails, people with a feature lose it, and others get it."""
    who = [
        number for number in range(20) if is_inside("app", "emails", 30, str(number))
    ]
    assert who == [1, 3, 7, 11, 16]


@pytest.mark.parametrize(
    "rules, user, reason",
    [
        ({"enabled": False}, "ana", "DISABLED"),
        ({}, "ana", "STATIC"),
        ({}, None, "STATIC"),
        ({"excluded_users": ["ana"]}, "ana", "EXCLUDED"),
        ({"rollout": "users", "users": ["ana"]}, "ana", "TARGETING_MATCH"),
        ({"rollout": "users", "users": ["ana"]}, "bia", "DEFAULT"),
        ({"rollout": "users", "users": ["ana"]}, None, "DEFAULT"),
        ({"rollout": "users", "percentage": 100}, "ana", "DEFAULT"),
        ({"rollout": "percentage", "users": ["ana"]}, "ana", "TARGETING_MATCH"),
        ({"rollout": "percentage"}, "ana", "DEFAULT"),
        ({"rollout": "percentage", "percentage": 100}, "ana", "SPLIT"),
        ({"rollout": "percentage", "percentage": 100}, None, "DEFAULT"),
    ],
)
def test_the_most_specific_rule_wins(rules, user, reason):
    flag = {
        "enabled": True,
        "rollout": "everyone",
        "percentage": 0,
        "users": [],
        "excluded_users": [],
    }
    assert evaluate("app", "emails", SimpleNamespace(**flag | rules), user) == reason
