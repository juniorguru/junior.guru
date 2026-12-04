from datetime import timedelta

import httpx2

from jg.coop.lib import loggers
from jg.coop.lib.apify import APIFY_API_KEY
from jg.coop.lib.cache import cache
from jg.coop.lib.mutations import is_allowed


# GitHub refuses to serve avatars to CircleCI whenever they aren't in its CDN
# cache (403 Forbidden), so on CI we download them through Apify's Web Fetch
WEB_FETCH_URL = "https://apify--web-fetch.apify.actor"

# Avatar URLs of users with a custom avatar change when the avatar changes
CACHE_EXPIRE = timedelta(days=30)


logger = loggers.from_path(__file__)


@cache(expire=CACHE_EXPIRE, tag="github-avatars")
def download_github_avatar(url: str) -> bytes:
    if is_allowed("apify"):
        logger.debug(f"Downloading avatar through Apify: {url}")
        response = httpx2.get(
            WEB_FETCH_URL,
            params=get_web_fetch_params(url),
            headers={"Authorization": f"Bearer {APIFY_API_KEY}"},
            timeout=120,
        )
    else:
        logger.debug(f"Downloading avatar directly: {url}")
        response = httpx2.get(url, follow_redirects=True, timeout=30)
    response.raise_for_status()
    return response.content


def get_web_fetch_params(url: str) -> dict[str, str]:
    return {"url": url, "formats": "raw", "unwrap": "true"}
