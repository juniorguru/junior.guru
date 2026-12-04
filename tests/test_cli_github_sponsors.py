from jg.coop.cli.github_sponsors import get_record


def test_get_record():
    sponsor = {
        "slug": "bob",
        "name": "Bob",
        "url": "https://github.com/bob",
        "avatar_url": "https://avatars.githubusercontent.com/u/1?v=4",
        "is_active": True,
    }

    assert get_record(sponsor, "avatars-sponsors/bob.png") == {
        "slug": "bob",
        "name": "Bob",
        "url": "https://github.com/bob",
        "is_active": True,
        "avatar_path": "avatars-sponsors/bob.png",
    }
