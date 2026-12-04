from jg.coop.sync.sponsors_github import parse_sponsors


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
                    },
                    {
                        "isActive": False,
                        "sponsorEntity": {
                            "login": "alice",
                            "name": None,
                            "url": "https://github.com/alice",
                            "avatarUrl": "https://avatars.githubusercontent.com/u/2?v=4",
                        },
                    },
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
        },
        {
            "slug": "alice",
            "name": None,
            "url": "https://github.com/alice",
            "avatar_url": "https://avatars.githubusercontent.com/u/2?v=4",
            "is_active": False,
        },
    ]
