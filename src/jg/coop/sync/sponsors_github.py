from pathlib import Path

import click
import yaml

from jg.coop.cli.sync import default_from_env, main as cli
from jg.coop.lib import loggers
from jg.coop.lib.github_sponsors import fetch_sponsors, get_sponsors_changes
from jg.coop.lib.yaml import YAMLConfig
from jg.coop.models.base import db
from jg.coop.models.sponsor import GitHubSponsor


logger = loggers.from_path(__file__)


class GitHubSponsorConfig(YAMLConfig):
    slug: str
    name: str | None
    url: str
    is_active: bool
    avatar_path: str | None


@cli.sync_command()
@click.option(
    "--path",
    default=Path("src/jg/coop/data/sponsors-github.yml"),
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.option(
    "--github-api-key", default=default_from_env("GITHUB_API_KEY"), required=True
)
@db.connection_context()
def main(path: Path, github_api_key: str):
    GitHubSponsor.drop_table()
    GitHubSponsor.create_table()

    logger.info(f"Loading GitHub sponsors from {path}")
    yaml_data = yaml.safe_load(path.read_text())
    records = [GitHubSponsorConfig(**item).model_dump() for item in yaml_data]
    for record in records:
        GitHubSponsor.create(**record)
    logger.info(f"Saved {GitHubSponsor.count()} GitHub sponsors")

    logger.info("Checking whether the recorded sponsors are up to date")
    if changes := get_sponsors_changes(records, fetch_sponsors(github_api_key)):
        for change in changes:
            logger.error(change)
        logger.error(
            f"Recorded GitHub sponsors in {path} are outdated! "
            "Run 'uv run jg github-sponsors' locally and commit the results"
        )
        raise click.Abort()
