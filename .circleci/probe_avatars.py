"""Temporary probe of GitHub avatar downloads through Apify from CircleCI"""

import os
import random
import time

import httpx2


HOSTS = ["https://apify--web-fetch.apify.actor", "https://a6sqhlnt4touihtub.apify.actor"]

USER_IDS = [269203534, 659610, 47515, 52129129, 85315909, 7804468]


def main() -> None:
    token = os.environ["APIFY_API_KEY"]
    sizes = iter(random.sample(range(100, 460), 100))
    failures = 0
    for user_id in USER_IDS:
        url = f"https://avatars.githubusercontent.com/u/{user_id}?s={next(sizes)}&v=4"
        direct = httpx2.get(url, timeout=30)
        print(f"direct: {direct.status_code} {direct.headers.get('x-cache')}  {url}")
        for host in HOSTS:
            start = time.monotonic()
            try:
                response = httpx2.get(
                    host,
                    params={"url": url, "formats": "raw", "unwrap": "true"},
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=120,
                )
                magic = response.content[:4]
                print(
                    f"  {host}: {response.status_code} "
                    f"{response.headers.get('content-type')} "
                    f"{len(response.content)}B magic={magic!r} "
                    f"{time.monotonic() - start:.1f}s"
                )
                if response.status_code != 200 or magic[:2] not in (b"\xff\xd8", b"\x89P"):
                    failures += 1
                    print(f"    body: {response.text[:300]!r}")
            except httpx2.HTTPError as e:
                failures += 1
                print(f"  {host}: ERROR {e!r}")
    if failures:
        raise SystemExit(f"{failures} failures")


if __name__ == "__main__":
    main()
