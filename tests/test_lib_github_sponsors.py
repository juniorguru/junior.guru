import pytest

from jg.coop.lib.github_sponsors import get_sponsors_changes, parse_sponsors


def sponsor(slug: str, is_active: bool, name: str = "Bob") -> dict:
    return {"slug": slug, "name": name, "is_active": is_active}


def test_parse_sponsors():
    data = {
        "user": {
            "sponsorshipsAsMaintainer": {
                "nodes": [
                    {
                        "isActive": True,
                        "sponsorEntity": {
                            "login": "bob",
                            "name": "Bob",
                            "url": "https://github.com/bob",
                            "avatarUrl": "https://avatars.githubusercontent.com/u/1?v=4",
                        },
                    }
                ]
            }
        }
    }

    assert parse_sponsors(data) == [
        {
            "slug": "bob",
            "name": "Bob",
            "url": "https://github.com/bob",
            "avatar_url": "https://avatars.githubusercontent.com/u/1?v=4",
            "is_active": True,
        }
    ]


def test_get_sponsors_changes_none():
    recorded = [sponsor("bob", True), sponsor("alice", False)]
    current = [sponsor("alice", False), sponsor("bob", True)]

    assert get_sponsors_changes(recorded, current) == []


def test_get_sponsors_changes_ignores_name():
    recorded = [sponsor("bob", True, name="Bob")]
    current = [sponsor("bob", True, name="Bobby")]

    assert get_sponsors_changes(recorded, current) == []


def test_get_sponsors_changes_ignores_slug_case():
    recorded = [sponsor("Bob", True)]
    current = [sponsor("bob", True)]

    assert get_sponsors_changes(recorded, current) == []


@pytest.mark.parametrize(
    "recorded, current, expected",
    [
        ([], [sponsor("bob", True)], ["bob sponsors now"]),
        ([sponsor("bob", False)], [sponsor("bob", True)], ["bob sponsors now"]),
        (
            [sponsor("bob", True)],
            [sponsor("bob", False)],
            ["bob doesn't sponsor anymore"],
        ),
        ([sponsor("bob", True)], [], ["bob doesn't sponsor anymore"]),
        ([sponsor("bob", False)], [], ["bob isn't listed by GitHub anymore"]),
        ([], [sponsor("bob", False)], ["bob is a new past sponsor"]),
    ],
)
def test_get_sponsors_changes(recorded, current, expected):
    assert get_sponsors_changes(recorded, current) == expected


def test_get_sponsors_changes_sorted():
    current = [sponsor("zoe", True), sponsor("adam", True)]

    assert get_sponsors_changes([], current) == [
        "adam sponsors now",
        "zoe sponsors now",
    ]
