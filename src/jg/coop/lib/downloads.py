import httpx2
from tenacity import retry_if_exception_type

from jg.coop.lib import loggers
from jg.coop.lib.retrying import retry


logger = loggers.from_path(__file__)


@retry(retry=retry_if_exception_type((httpx2.RequestError, httpx2.HTTPStatusError)))
def download_bytes(
    url: str,
    *,
    params: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 120,
) -> bytes:
    logger.debug(f"Downloading {url}")
    response = httpx2.get(
        url, params=params, headers=headers, follow_redirects=True, timeout=timeout
    )
    response.raise_for_status()
    return response.content
