from jg.coop.lib.github_avatars import get_web_fetch_params


def test_get_web_fetch_params():
    url = "https://avatars.githubusercontent.com/u/1?v=4"

    assert get_web_fetch_params(url) == {
        "url": url,
        "formats": "raw",
        "unwrap": "true",
    }
