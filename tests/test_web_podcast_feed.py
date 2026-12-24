from datetime import UTC, date, datetime

import pytest
from lxml import etree

from jg.coop.models.podcast import PodcastEpisode
from jg.coop.web.podcast_feed import build_podcast_feed, format_duration


NAMESPACES = {
    "atom": "http://www.w3.org/2005/Atom",
    "itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd",
    "podcast": "https://podcastindex.org/namespace/1.0",
}


def create_episode(**kwargs) -> PodcastEpisode:
    return PodcastEpisode(
        **{
            "number": 0,
            "publish_on": date(2022, 1, 1),
            "title": "Startujeme!",
            "image_path": "avatars-participants/honza-javorek.jpg",
            "media_slug": "0000",
            "media_url": "https://podcast.junior.guru/episodes/0000.mp3",
            "media_size": 2635792,
            "media_type": "audio/mpeg",
            "media_duration_s": 188,
            "description": "Jak **začít** s programováním?",
        }
        | kwargs
    )


def parse_channel(episodes: list[PodcastEpisode]) -> etree._Element:
    xml = build_podcast_feed(
        episodes,
        copyright_year=2024,
        built_at=datetime(2026, 12, 24, 20, 45, 48, tzinfo=UTC),
    )
    return etree.fromstring(xml).find("channel")


def xpath(element: etree._Element, path: str) -> list:
    return element.xpath(path, namespaces=NAMESPACES)


@pytest.mark.parametrize(
    "path, expected",
    [
        ("title/text()", ["Junior Guru: programování a kariéra v IT"]),
        ("link/text()", ["https://junior.guru/podcast/"]),
        ("language/text()", ["cs"]),
        ("copyright/text()", ["© 2024 Pavlína Froňková, Jan Javorek"]),
        ("lastBuildDate/text()", ["Thu, 24 Dec 2026 20:45:48 +0000"]),
        ("webMaster/text()", ["honza@junior.guru (Honza Javorek)"]),
        ("itunes:explicit/text()", ["no"]),
        ("itunes:author/text()", ["Pája Froňková and Honza Javorek"]),
        ("itunes:owner/itunes:email/text()", ["honza@junior.guru"]),
        ("itunes:image/@href", ["https://junior.guru/static/podcast-v1.png"]),
        ("itunes:category/@text", ["Technology", "Business", "Education"]),
        ("atom:link[@rel='self']/@href", ["https://junior.guru/api/podcast.xml"]),
        (
            "podcast:funding/@url",
            ["https://junior.guru/club/", "https://junior.guru/love/"],
        ),
    ],
)
def test_build_podcast_feed_channel(path: str, expected: list[str]):
    assert xpath(parse_channel([create_episode()]), path) == expected


@pytest.mark.parametrize(
    "path, expected",
    [
        ("title/text()", ["#0 Startujeme!"]),
        ("link/text()", ["https://junior.guru/podcast/0/"]),
        ("guid/text()", ["podcast.junior.guru#0000"]),
        ("guid/@isPermaLink", ["false"]),
        ("enclosure/@url", ["https://podcast.junior.guru/episodes/0000.mp3"]),
        ("enclosure/@length", ["2635792"]),
        ("enclosure/@type", ["audio/mpeg"]),
        ("itunes:duration/text()", ["03:08"]),
        ("pubDate/text()", ["Sat, 01 Jan 2022 01:42:42 +0100"]),
        (
            "itunes:image/@href",
            ["https://junior.guru/static/avatars-participants/honza-javorek.jpg"],
        ),
    ],
)
def test_build_podcast_feed_item(path: str, expected: list[str]):
    item = parse_channel([create_episode()]).find("item")

    assert xpath(item, path) == expected


def test_build_podcast_feed_item_description_is_html_with_club_ad():
    description = parse_channel([create_episode()]).findtext("item/description")

    assert description.startswith(
        "<p>Jak <strong>začít</strong> s programováním?</p>\n<hr>\n"
    )
    assert '<a href="https://junior.guru/club/">Klub</a>' in description


def test_build_podcast_feed_numbers_episodes_from_one():
    channel = parse_channel(
        [
            create_episode(number=0),
            create_episode(number=1, publish_on=date(2022, 1, 15)),
        ]
    )

    assert xpath(channel, "item/itunes:episode/text()") == ["1", "2"]
    assert xpath(channel, "item/podcast:episode/text()") == ["1", "2"]
    assert xpath(channel, "item/podcast:episode/@display") == ["#0", "#1"]


def test_build_podcast_feed_is_published_with_latest_episode():
    channel = parse_channel(
        [
            create_episode(number=0, publish_on=date(2022, 1, 1)),
            create_episode(number=1, publish_on=date(2022, 7, 15)),
        ]
    )

    assert channel.findtext("pubDate") == "Fri, 15 Jul 2022 01:42:42 +0200"


@pytest.mark.parametrize(
    "seconds, expected",
    [
        (8, "00:08"),
        (188, "03:08"),
        (3599, "59:59"),
        (3600, "01:00:00"),
        (4210, "01:10:10"),
    ],
)
def test_format_duration(seconds: int, expected: str):
    assert format_duration(seconds) == expected
