"""
Renders sample thumbnails and posters, to compare their pixels before and after

Temporary, for consolidating CSS. Usage:

    uv run python scripts/render_thumbnails.py .compare/thumbnails-after
"""

import shutil
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import click

from jg.coop.lib.images import init_templates_cache, render_image_file
from jg.coop.lib.template_filters import icon, local_time, weekday
from jg.coop.sync.organizations import POSTER_SIZE, find_logo
from jg.coop.sync.thumbnails import get_thumbnail_context


BUILDS_DIR = Path(".compare")

FILTERS = {"local_time": local_time, "weekday": weekday, "icon": icon}


@click.command()
@click.argument("output", type=click.Path(path_type=Path))
def main(output: Path):
    if not output.resolve().is_relative_to(BUILDS_DIR.resolve()):
        raise click.BadParameter(f"must be under {BUILDS_DIR}/", param_hint="OUTPUT")
    # existing images wouldn't be rendered again
    shutil.rmtree(output, ignore_errors=True)
    init_templates_cache()

    page = SimpleNamespace(
        meta={"title": "Jak se naučit programovat a získat první práci v IT"},
        mainnav_name="Příručka",
        dest_uri="handbook/index.html",
    )
    event = {
        "title": "Jak na pohovor, když nemáš žádnou praxi",
        "image_path": "avatars-participants/adam-kral.jpg",
        "subheading": "Adam Král, programátor",
        "date": datetime(2026, 3, 17, 17, 0),
        "button_heading": "Sleduj na",
        "button_link": "youtube.com/@juniordotguru",
        "platforms": ["discord", "youtube"],
    }
    sponsor = {"sponsor_name": "Apify", "sponsor_logo_path": find_logo("apify")}
    for width, height, template_name, context, prefix in [
        (1280, 720, "thumbnail.jinja", get_thumbnail_context(page), "page"),
        (1280, 720, "thumbnail.jinja", event, "event"),
        (POSTER_SIZE, POSTER_SIZE, "sponsor.jinja", sponsor, "sponsor"),
    ]:
        path = render_image_file(
            width,
            height,
            template_name,
            context,
            output,
            filters=FILTERS,
            prefix=prefix,
        )
        click.echo(path)


if __name__ == "__main__":
    main()
