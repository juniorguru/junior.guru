from io import BytesIO
from pathlib import Path

import click
import httpx2
import yaml
from PIL import Image

from jg.coop.cli.sync import default_from_env
from jg.coop.lib import loggers
from jg.coop.lib.github_sponsors import fetch_sponsors


logger = loggers.from_path(__file__)


DATA_PATH = Path("src/jg/coop/data/sponsors-github.yml")

IMAGES_DIR = Path("src/jg/coop/images")

AVATARS_DIR = IMAGES_DIR / "avatars-sponsors"

AVATAR_SIZE_PX = 120


@click.command()
@click.option(
    "--github-api-key", default=default_from_env("GITHUB_API_KEY"), required=True
)
@click.option("--path", "data_path", default=DATA_PATH, type=click.Path(path_type=Path))
@click.option(
    "--avatars-dir",
    default=AVATARS_DIR,
    type=click.Path(file_okay=False, path_type=Path),
)
def main(github_api_key: str, data_path: Path, avatars_dir: Path):
    """Records GitHub Sponsors and their avatars to the repository

    GitHub refuses to serve avatars to CircleCI, so this runs manually
    on a local machine and the results get committed. The sync only loads
    the recorded data and checks whether it's up to date.
    """
    logger.info("Fetching GitHub sponsors")
    sponsors = fetch_sponsors(github_api_key)
    logger.info(f"Found {len(sponsors)} sponsors")

    logger.info(f"Removing avatars from {avatars_dir}")
    avatars_dir.mkdir(parents=True, exist_ok=True)
    for path in avatars_dir.glob("*.png"):
        path.unlink()

    records = []
    for sponsor in sponsors:
        avatar_path = None
        if sponsor["is_active"]:
            image_path = avatars_dir / f"{sponsor['slug']}.png"
            download_avatar(sponsor["avatar_url"], image_path)
            avatar_path = str(image_path.relative_to(IMAGES_DIR))
        records.append(get_record(sponsor, avatar_path))

    logger.info(f"Saving {len(records)} sponsors to {data_path}")
    data_path.write_text(yaml.safe_dump(records, allow_unicode=True, sort_keys=False))


def get_record(sponsor: dict, avatar_path: str | None) -> dict:
    return {
        "slug": sponsor["slug"],
        "name": sponsor["name"],
        "url": sponsor["url"],
        "is_active": sponsor["is_active"],
        "avatar_path": avatar_path,
    }


def download_avatar(url: str, path: Path) -> None:
    logger.info(f"Downloading avatar {url}")
    response = httpx2.get(url, follow_redirects=True, timeout=30)
    response.raise_for_status()
    image = Image.open(BytesIO(response.content))
    image.thumbnail((AVATAR_SIZE_PX, AVATAR_SIZE_PX))
    image.save(path, "PNG")
