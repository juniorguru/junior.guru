from collections.abc import Sequence
from datetime import datetime
from email.utils import format_datetime

from lxml import etree
from lxml.builder import ElementMaker

from jg.coop.lib.brand import (
    BOT_USER_AGENT,
    CONTACT_EMAIL,
    FOUNDER_NAME,
    PODCAST_FEED_URL,
    PODCAST_IMAGE_URL,
    PODCAST_NAME,
    PODCAST_URL,
    site_url,
    static_url,
)
from jg.coop.lib.md import md
from jg.coop.models.podcast import PodcastEpisode


NAMESPACES = {
    "atom": "http://www.w3.org/2005/Atom",
    "itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd",
    "dc": "http://purl.org/dc/elements/1.1/",
    "podcast": "https://podcastindex.org/namespace/1.0",
}

RSS = ElementMaker(nsmap=NAMESPACES)

ATOM = ElementMaker(namespace=NAMESPACES["atom"], nsmap=NAMESPACES)

ITUNES = ElementMaker(namespace=NAMESPACES["itunes"], nsmap=NAMESPACES)

DC = ElementMaker(namespace=NAMESPACES["dc"], nsmap=NAMESPACES)

PODCAST = ElementMaker(namespace=NAMESPACES["podcast"], nsmap=NAMESPACES)

HOST_NAME = "Pája Froňková"

DESCRIPTION = (
    "Jsme tu pro všechny juniory v IT! "
    "Jak začít s programováním? Jak najít práci v IT? "
    "Přinášíme odpovědi, inspiraci, motivaci."
)

# Apple Podcasts treats the first category as the main one
CATEGORIES = ["Technology", "Business", "Education"]

CLUB_AD = (
    "\n\n"
    "<hr>\n"
    "Jsou věci, se kterými ti kurz programování nepomůže. "
    "A proto je tady junior.guru. "
    "Průvodce na cestě do IT, který s tebou bude od začátku až do konce."
    "\n\n"
    f"- **[Klub]({site_url('club/')}):** "
    "Komunita na Discordu pro začátečníky a všechny, kdo jim chtějí pomáhat"
    "\n"
    f"- **[Příručka]({site_url('handbook/')}):** "
    "Rady, které ti pomůžou se základní orientací a se sháněním práce v oboru"
    "\n"
    f"- **[Kurzy]({site_url('courses/')}):** "
    "Katalog kurzů, ať si můžeš vybrat podle parametrů a recenzí, ne podle reklamy"
    "\n"
    f"- **[Práce]({site_url('jobs/')}):** "
    "Pracovní inzeráty vyloženě pro juniory, ať to nemusíš složitě hledat a třídit jinde"
    "\n"
    f"- **[Inspirace]({site_url('news/')}):** "
    "Podcasty, přednášky, články a další zdroje, které tě posunou a namotivují"
)


def build_podcast_feed(
    episodes: Sequence[PodcastEpisode], copyright_year: int, built_at: datetime
) -> bytes:
    """Build podcast RSS from episodes sorted from the oldest to the newest"""
    rss = RSS.rss(
        RSS.channel(
            RSS.title(PODCAST_NAME),
            RSS.link(PODCAST_URL),
            RSS.description(DESCRIPTION),
            ITUNES.explicit("no"),
            RSS.copyright(f"© {copyright_year} Pavlína Froňková, Jan Javorek"),
            RSS.docs("http://www.rssboard.org/rss-specification"),
            RSS.generator(BOT_USER_AGENT),
            RSS.language("cs"),
            RSS.lastBuildDate(format_datetime(built_at)),
            ITUNES.author(f"{HOST_NAME} and {FOUNDER_NAME}"),
            DC.creator(HOST_NAME),
            DC.creator(f"{FOUNDER_NAME} <{CONTACT_EMAIL}>"),
            RSS.pubDate(format_datetime(episodes[-1].publish_at_prg)),
            RSS.webMaster(f"{CONTACT_EMAIL} ({FOUNDER_NAME})"),
            *[ITUNES.category(text=category) for category in CATEGORIES],
            ITUNES.image(href=PODCAST_IMAGE_URL),
            ITUNES.owner(ITUNES.name(FOUNDER_NAME), ITUNES.email(CONTACT_EMAIL)),
            ATOM.link(href=PODCAST_FEED_URL, rel="self", type="application/rss+xml"),
            PODCAST.funding("Přidej se do klubu junior.guru", url=site_url("club/")),
            PODCAST.funding("Přispěj junior.guru", url=site_url("love/")),
            *[
                build_item(episode, position)
                for position, episode in enumerate(episodes, start=1)
            ],
        ),
        version="2.0",
    )
    return etree.tostring(
        rss, encoding="UTF-8", xml_declaration=True, pretty_print=True
    )


def build_item(episode: PodcastEpisode, position: int) -> etree._Element:
    return RSS.item(
        RSS.title(episode.format_title(number=True)),
        RSS.link(episode.url),
        RSS.description(etree.CDATA(md(episode.description + CLUB_AD))),
        RSS.guid(episode.global_id, isPermaLink="false"),
        RSS.enclosure(
            url=episode.media_url,
            length=str(episode.media_size),
            type=episode.media_type,
        ),
        ITUNES.duration(format_duration(episode.media_duration_s)),
        RSS.pubDate(format_datetime(episode.publish_at_prg)),
        ITUNES.image(href=static_url(episode.image_path)),
        # Not the episode number, as that starts at 0 and iTunes requires non-zero
        ITUNES.episode(str(position)),
        PODCAST.episode(str(position), display=f"#{episode.number}"),
    )


def format_duration(seconds: int) -> str:
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours:02}:{minutes:02}:{seconds:02}"
    return f"{minutes:02}:{seconds:02}"
