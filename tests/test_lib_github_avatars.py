import pytest

from jg.coop.lib.github_avatars import (
    WEB_FETCH_URL,
    AvatarRequest,
    get_avatar_request,
)


AVATAR_URL = "https://avatars.githubusercontent.com/u/1?v=4"


@pytest.mark.parametrize("apify_api_key", [None, ""])
def test_get_avatar_request_without_apify_key_goes_directly(apify_api_key):
    assert get_avatar_request(AVATAR_URL, apify_api_key) == AvatarRequest(AVATAR_URL)


def test_get_avatar_request_with_apify_key_goes_through_web_fetch():
    assert get_avatar_request(AVATAR_URL, "key123") == AvatarRequest(
        WEB_FETCH_URL,
        params={"url": AVATAR_URL, "formats": "raw", "unwrap": "true"},
        headers={"Authorization": "Bearer key123"},
    )
