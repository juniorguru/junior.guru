from dataclasses import dataclass, field
from datetime import timedelta

import httpx2
from tenacity import retry_if_exception_type

from jg.coop.lib import loggers
from jg.coop.lib.apify import APIFY_API_KEY
from jg.coop.lib.cache import cache
from jg.coop.lib.retrying import retry


# GitHub refuses to serve avatars to CircleCI whenever they aren't in its CDN
# cache (403 Forbidden), so wherever there's an Apify key, we download them
# through Apify's Web Fetch
WEB_FETCH_URL = "https://apify--web-fetch.apify.actor"

# Avatar URLs of users with a custom avatar change when the avatar changes
CACHE_EXPIRE = timedelta(days=30)


logger = loggers.from_path(__file__)


@dataclass(frozen=True)
class AvatarRequest:
    url: str
    params: dict[str, str] = field(default_factory=dict)
    headers: dict[str, str] = field(default_factory=dict)


@cache(expire=CACHE_EXPIRE, tag="github-avatars")
@retry(retry=retry_if_exception_type((httpx2.RequestError, httpx2.HTTPStatusError)))
def download_github_avatar(url: str) -> bytes:
    request = get_avatar_request(url, APIFY_API_KEY)
    logger.debug(f"Downloading avatar {url} from {request.url}")
    response = httpx2.get(
        request.url,
        params=request.params,
        headers=request.headers,
        follow_redirects=True,
        timeout=120,
    )
    response.raise_for_status()
    return response.content


def get_avatar_request(url: str, apify_api_key: str | None) -> AvatarRequest:
    if not apify_api_key:
        return AvatarRequest(url)
    return AvatarRequest(
        WEB_FETCH_URL,
        params={"url": url, "formats": "raw", "unwrap": "true"},
        headers={"Authorization": f"Bearer {apify_api_key}"},
    )
