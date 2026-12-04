from pathlib import Path

from githubkit import GitHub


SPONSORS_GQL = (Path(__file__).parent / "github_sponsors.gql").read_text()

GITHUB_PERSONAL_USERNAME = "honzajavorek"


def fetch_sponsors(github_api_key: str) -> list[dict]:
    with GitHub(github_api_key) as github:
        data = github.graphql(SPONSORS_GQL, {"login": GITHUB_PERSONAL_USERNAME})
    return parse_sponsors(data)


def parse_sponsors(data: dict) -> list[dict]:
    return [
        {
            "slug": node["sponsorEntity"]["login"],
            "name": node["sponsorEntity"]["name"],
            "url": node["sponsorEntity"]["url"],
            "avatar_url": node["sponsorEntity"]["avatarUrl"],
            "is_active": node["isActive"],
        }
        for node in data["user"]["sponsorshipsAsMaintainer"]["nodes"]
    ]


def get_sponsors_changes(recorded: list[dict], current: list[dict]) -> list[str]:
    """Describes who started or stopped sponsoring since the data was recorded"""
    recorded_statuses = get_statuses(recorded)
    current_statuses = get_statuses(current)
    changes = []
    for slug in sorted(recorded_statuses.keys() | current_statuses.keys()):
        was_active = recorded_statuses.get(slug)
        is_active = current_statuses.get(slug)
        if was_active == is_active:
            continue
        if is_active:
            changes.append(f"{slug} sponsors now")
        elif was_active:
            changes.append(f"{slug} doesn't sponsor anymore")
        elif is_active is None:
            changes.append(f"{slug} isn't listed by GitHub anymore")
        else:
            changes.append(f"{slug} is a new past sponsor")
    return changes


def get_statuses(sponsors: list[dict]) -> dict[str, bool]:
    return {sponsor["slug"].lower(): sponsor["is_active"] for sponsor in sponsors}
