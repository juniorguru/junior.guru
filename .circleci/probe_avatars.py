"""Temporary probe of GitHub avatar downloads from CircleCI"""

import os
import subprocess
import time
import urllib.error
import urllib.request

import httpx2
from githubkit import GitHub


URLS = [
    # failing on CircleCI
    "https://avatars.githubusercontent.com/u/827862?v=4",
    "https://avatars.githubusercontent.com/u/32132?v=4",
    # working on CircleCI
    "https://avatars.githubusercontent.com/u/22467776?u=21f897e8e5ea66a6bb8e57f7ece66d78e8797a07&v=4",
    "https://avatars.githubusercontent.com/u/12471149?u=1af46e7012424b928abf0ec20152d82523b347d0&v=4",
    # variants of the failing ones
    "https://avatars.githubusercontent.com/u/827862?s=120&v=4",
    "https://avatars.githubusercontent.com/u/827862",
    "https://github.com/tricoder42.png",
    "https://avatars.githubusercontent.com/u/32132?s=120&v=4",
]

BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)

INTERESTING_HEADERS = [
    "content-type",
    "content-length",
    "server",
    "via",
    "x-cache",
    "x-served-by",
    "x-github-request-id",
    "x-github-edge-region",
    "retry-after",
    "location",
]


def main() -> None:
    node = os.environ.get("CIRCLE_NODE_INDEX", "?")
    ip = subprocess.run(
        ["curl", "-sS", "--max-time", "10", "https://api.ipify.org"],
        capture_output=True,
        text=True,
    ).stdout.strip()
    print(f"### node {node}, egress IP {ip}")

    for label, fetch in [
        ("httpx2 default UA", fetch_httpx2),
        ("httpx2 browser UA", lambda url: fetch_httpx2(url, BROWSER_UA)),
        ("urllib default UA", fetch_urllib),
        ("curl default UA", fetch_curl),
    ]:
        print(f"\n## {label}")
        for url in URLS:
            print(f"{fetch(url)}  {url}")
            time.sleep(0.5)

    print("\n## like the sync: GraphQL first, then avatarUrl from the response")
    gql = open("src/jg/coop/sync/sponsors_github/sponsors.gql").read()
    with GitHub(os.environ["GITHUB_API_KEY"]) as github:
        data = github.graphql(gql, {"login": "honzajavorek"})
        for node in data["user"]["sponsorshipsAsMaintainer"]["nodes"]:
            entity = node["sponsorEntity"]
            url = entity["avatarUrl"]
            print(f"{fetch_httpx2(url)}  {entity['login']} active={node['isActive']}  {url}")

    print("\n## httpx2 default UA, failing URL repeated with 5s delay")
    for _ in range(3):
        print(fetch_httpx2(URLS[0]))
        time.sleep(5)


def fetch_httpx2(url: str, user_agent: str | None = None) -> str:
    headers = {"User-Agent": user_agent} if user_agent else {}
    try:
        response = httpx2.get(url, headers=headers, follow_redirects=True, timeout=30)
    except httpx2.HTTPError as e:
        return f"ERROR {e!r}"
    return describe(response.status_code, response.headers, response.content)


def fetch_urllib(url: str) -> str:
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            return describe(response.status, response.headers, response.read())
    except urllib.error.HTTPError as e:
        return describe(e.code, e.headers, e.read())
    except Exception as e:
        return f"ERROR {e!r}"


def fetch_curl(url: str) -> str:
    result = subprocess.run(
        [
            "curl",
            "-sS",
            "-L",
            "-o",
            "/dev/null",
            "-w",
            "%{http_code} %{size_download}B",
            url,
        ],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() or result.stderr.strip()


def describe(status: int, headers, body: bytes) -> str:
    text = f"{status} {len(body)}B"
    if status != 200:
        header_text = ", ".join(
            f"{name}={headers.get(name)}"
            for name in INTERESTING_HEADERS
            if headers.get(name)
        )
        text += f"\n    headers: {header_text}\n    body: {body[:300]!r}"
    return text


if __name__ == "__main__":
    main()
