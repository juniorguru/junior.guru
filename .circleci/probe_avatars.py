"""Temporary probe of GitHub avatar downloads from CircleCI"""

import os
import random
import subprocess
import time

import httpx2


USER_IDS = [
    659610, 47515, 52129129, 85315909, 56041262, 38294198,
    7804468, 7225023, 4288542, 740303, 2905043, 1966648,
]  # fmt: skip

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://github.com/",
}


def main() -> None:
    node = os.environ.get("CIRCLE_NODE_INDEX", "?")
    ip = subprocess.run(
        ["curl", "-sS", "--max-time", "10", "https://api.ipify.org"],
        capture_output=True,
        text=True,
    ).stdout.strip()
    print(f"### node {node}, egress IP {ip}")

    # unique sizes guarantee CDN cache misses
    sizes = iter(random.sample(range(100, 460), 300))

    for label, headers, delay in [
        ("default UA, no delay", {}, 0),
        ("browser headers, no delay", BROWSER_HEADERS, 0),
        ("default UA, 3s delay", {}, 3),
    ]:
        print(f"\n## {label}")
        for user_id in USER_IDS:
            url = f"https://avatars.githubusercontent.com/u/{user_id}?s={next(sizes)}&v=4"
            print(f"{fetch(url, headers)}  {url}")
            time.sleep(delay)

    print("\n## retries of a fresh URL until it works")
    for user_id in USER_IDS[:4]:
        url = f"https://avatars.githubusercontent.com/u/{user_id}?s={next(sizes)}&v=4"
        print(url)
        for wait in [0, 2, 5, 10, 20]:
            time.sleep(wait)
            print(f"  after {wait}s: {fetch(url, {})}")

    print("\n## plain URLs without size, as the sync uses them")
    for user_id in USER_IDS:
        url = f"https://avatars.githubusercontent.com/u/{user_id}?v=4"
        print(f"{fetch(url, {})}  {url}")


def fetch(url: str, headers: dict) -> str:
    try:
        response = httpx2.get(url, headers=headers, follow_redirects=True, timeout=30)
    except httpx2.HTTPError as e:
        return f"ERROR {e!r}"
    return f"{response.status_code} {response.headers.get('x-cache')} {len(response.content)}B"


if __name__ == "__main__":
    main()
