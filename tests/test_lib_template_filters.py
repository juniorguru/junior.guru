from collections import namedtuple
from datetime import UTC, date, datetime, timedelta

import pytest
from mkdocs.structure.files import File

from jg.coop.lib import template_filters


def test_remove_p():
    markup = str(
        template_filters.remove_p(
            '<p>call me <b>maybe</b></p>  \n<p class="hello">call me Honza</p>'
        )
    )
    assert markup == "call me <b>maybe</b>  \ncall me Honza"


@pytest.mark.parametrize(
    "dt, expected",
    [
        (datetime(2020, 4, 21, 12, 1, 48), "14:01"),
        (datetime(2020, 4, 21, 20, 30, 00, tzinfo=UTC), "22:30"),
        (datetime(2020, 4, 21, 5, 0, 48), "7:00"),
    ],
)
def test_local_time(dt, expected):
    assert template_filters.local_time(dt) == expected


@pytest.mark.parametrize(
    "dt, expected",
    [
        (datetime(2020, 4, 21, 12, 1, 48), "úterý"),
        (date(2020, 4, 21), "úterý"),
    ],
)
def test_weekday(dt, expected):
    assert template_filters.weekday(dt) == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        pytest.param(134, "134", id="hundreds"),
        pytest.param(2179, "2.179", id="thousands"),
        pytest.param(21790, "21.790", id="tens thousands"),
    ],
)
def test_thousands(value, expected):
    assert template_filters.thousands(value) == expected


@pytest.mark.parametrize(
    "items,n,expected",
    [
        pytest.param(
            ["x"],
            4,
            {"x"},
            id="len(items) < n",
        ),
        pytest.param(
            ["x", "y"],
            2,
            {"x", "y"},
            id="len(items) == n",
        ),
    ],
)
def test_sample(items, n, expected):
    assert set(template_filters.sample(items, n)) == expected


def test_sample_random():
    random_called = False

    def random_sample(items, n):
        nonlocal random_called
        random_called = True
        return items[:n]

    assert set(
        template_filters.sample(["x", "y", "z"], 2, sample_fn=random_sample)
    ) == {"x", "y"}
    assert random_called is True


StubJob = namedtuple("Job", ["id", "is_submitted"])


@pytest.mark.parametrize(
    "jobs,n,expected",
    [
        pytest.param(
            [StubJob(id=1, is_submitted=False), StubJob(id=2, is_submitted=False)],
            4,
            {StubJob(id=1, is_submitted=False), StubJob(id=2, is_submitted=False)},
            id="len(jobs) < n",
        ),
        pytest.param(
            [StubJob(id=1, is_submitted=False), StubJob(id=2, is_submitted=False)],
            2,
            {StubJob(id=1, is_submitted=False), StubJob(id=2, is_submitted=False)},
            id="len(jobs) == n",
        ),
        pytest.param(
            [
                StubJob(id=1, is_submitted=False),
                StubJob(id=2, is_submitted=True),
                StubJob(id=3, is_submitted=True),
            ],
            2,
            {StubJob(id=2, is_submitted=True), StubJob(id=3, is_submitted=True)},
            id="preferred jobs have priority",
        ),
    ],
)
def test_sample_jobs(jobs, n, expected):
    assert set(template_filters.sample_jobs(jobs, n)) == expected


def test_sample_jobs_not_enough_preferred_jobs():
    random_called = False

    def random_sample(jobs, n):
        nonlocal random_called
        random_called = True
        return jobs[:n]

    assert set(
        template_filters.sample_jobs(
            [
                StubJob(id=1, is_submitted=False),
                StubJob(id=2, is_submitted=True),
                StubJob(id=3, is_submitted=False),
            ],
            2,
            sample_fn=random_sample,
        )
    ) == {
        StubJob(id=1, is_submitted=False),
        StubJob(id=2, is_submitted=True),
    }
    assert random_called is True


def test_icon():
    markup = template_filters.icon("check-square")

    assert str(markup) == '<i class="bi bi-check-square"></i>'


def test_icon_with_alt():
    markup = template_filters.icon("check-square", alt="Alt Text")

    assert (
        str(markup)
        == '<i class="bi bi-check-square" role="img" aria-label="Alt Text"></i>'
    )


def test_icon_with_classes():
    markup = template_filters.icon("check-square", "text-success bi")

    assert str(markup) == '<i class="bi bi-check-square text-success"></i>'


def test_docs_url():
    assert (
        template_filters.docs_url(
            [
                File("privacy.md", "src/jg/coop/web/docs", "public", True),
                File("club.md", "src/jg/coop/web/docs", "public", True),
                File("topics/csharp.md", "src/jg/coop/web/docs", "public", True),
            ],
            "club.md",
        )
        == "club/"
    )


def test_revenue_categories():
    assert template_filters.revenue_categories(
        {
            "donations": 10,
            "jobs": 20,
            "memberships": 1,
            "sponsorships": 4,
        }
    ) == [
        ("inzerce práce", 20),
        ("dobrovolné příspěvky", 10),
        ("sponzoři", 4),
        ("členství v klubu", 1),
    ]


def test_revenue_categories_less():
    assert template_filters.revenue_categories(
        {
            "sponsorships": 4,
            "jobs": 20,
        }
    ) == [
        ("inzerce práce", 20),
        ("sponzoři", 4),
    ]


def test_revenue_categories_unknown():
    with pytest.raises(KeyError):
        template_filters.revenue_categories(
            {
                "! doesnt exist !": 20,
                "sponsorships": 4,
            }
        )


def test_money_breakdown_ptc():
    assert template_filters.money_breakdown_ptc(
        {
            "discord": 300,
            "lawyer": 500,
            "tax": 100,
        }
    ) == {
        "discord": 34,
        "lawyer": 56,
        "tax": 12,
    }


@pytest.mark.parametrize(
    "url, expected",
    [
        ("http://honzajavorek.cz", "static/screenshots/honzajavorek-cz.webp"),
        (
            "https://www.youtube.com/watch?v=123",
            "static/screenshots/youtube-com-watch-v-123.webp",
        ),
        (
            "https://cs.wikipedia.org/wiki/Ildik%C3%B3_(jm%C3%A9no)",
            "static/screenshots/cs-wikipedia-org-wiki-ildiko-jmeno.webp",
        ),
        (
            "https://coreskill.cz/?utm_source=junior.guru&utm_medium=web&utm_campaign=catalog",
            "static/screenshots/coreskill-cz.webp",
        ),
    ],
)
def test_screenshot_url(url, expected):
    assert template_filters.screenshot_url(url) == expected


@pytest.mark.parametrize(
    "url, expected",
    [
        (
            "http://honzajavorek.cz",
            "honzajavorek.cz",
        ),
        (
            "https://www.youtube.com/watch?v=123",
            "youtube.com/watch?v=123",
        ),
        (
            "https://cs.wikipedia.org/wiki/Ildik%C3%B3_(jm%C3%A9no)",
            "cs.wikipedia.org/wiki/Ildikó_(jméno)",
        ),
        (
            "https://coreskill.cz/?utm_source=junior.guru&utm_medium=web&utm_campaign=catalog",
            "coreskill.cz",
        ),
        (
            "https://web.archive.org/web/20241212205702/https://www.codingbootcamp.cz",
            "web.archive.org/web/20241212205702/https://www.codingbootcamp.cz",
        ),
    ],
)
def test_nice_url(url: str, expected: str):
    assert template_filters.nice_url(url) == expected


@pytest.mark.parametrize(
    "url, expected",
    [
        (
            "https://coreskill.cz/?utm_source=junior.guru&utm_medium=web&utm_campaign=catalog",
            "https://coreskill.cz/?utm_source=junior.guru&utm_medium=web&utm_campaign=catalog",
        ),
        (
            "https://web.archive.org/web/20241212205702/https://www.codingbootcamp.cz",
            "https://www.codingbootcamp.cz",
        ),
    ],
)
def test_unwrap_webarchive_url(url: str, expected: str):
    assert template_filters.unwrap_webarchive_url(url) == expected


@pytest.mark.parametrize(
    "url, expected",
    [
        (
            "https://github.com/apify/apify-docs/issues/1243#issuecomment-2418055868",
            "github.com/apify/apify-docs#1243",
        ),
        (
            "https://github.com/apify/apify-docs/pull/1907/files",
            "github.com/apify/apify-docs#1907",
        ),
    ],
)
def test_github_url(url: str, expected: str):
    assert template_filters.github_url(url) == expected


def test_github_url_error():
    with pytest.raises(ValueError):
        template_filters.github_url("https://example.com")


@pytest.mark.parametrize(
    "seconds, expected",
    [
        (60 * 1, "1min"),
        (60 * 10, "10min"),
        (60 * 20, "20min"),
        (60 * 25, "25min"),
        (60 * 30, "30min"),
        (60 * 50, "1h"),
        (60 * 53, "1h"),
        (60 * 55, "1h"),
        (60 * 60, "1h"),
        (60 * 61, "1h"),
        (60 * 81, "1,5h"),
        (60 * 1501, "25h"),
    ],
)
def test_hours(seconds: int, expected: str):
    assert template_filters.hours(seconds) == expected


@pytest.mark.parametrize(
    "url, expected_icon, expected_text",
    [
        (
            "https://ai.bleeding.dev/",
            "link-45deg",
            "ai.bleeding.dev",
        ),
        (
            "https://github.com/gedrex",
            "github",
            "@gedrex",
        ),
        (
            "https://github.com/MewsSystems/developers",
            "github",
            "@MewsSystems",
        ),
        (
            "https://twitter.com/datasciencefox",
            "twitter-x",
            "@datasciencefox",
        ),
        (
            "https://witter.cz/@Lwicze",
            "mastodon",
            "@Lwicze@witter.cz",
        ),
        (
            "https://mastodon.social/@dmajda",
            "mastodon",
            "@dmajda@mastodon.social",
        ),
        (
            "https://mastodonczech.cz/@user",
            "mastodon",
            "@user@mastodonczech.cz",
        ),
        (
            "https://mamutovo.cz/@user",
            "mastodon",
            "@user@mamutovo.cz",
        ),
        (
            "https://f.cz/@user",
            "mastodon",
            "@user@f.cz",
        ),
        (
            "https://fosstodon.org/@user",
            "mastodon",
            "@user@fosstodon.org",
        ),
        (
            "https://www.instagram.com/matejkotrba/",
            "instagram",
            "@matejkotrba",
        ),
        (
            "https://www.linkedin.com/in/evapavlikova/",
            "linkedin",
            "in/evapavlikova",
        ),
        (
            "https://www.linkedin.com/in/lea-bradáčová-2b931841/",
            "linkedin",
            "in/lea-bradáčová-2b931841",
        ),
        (
            "https://www.linkedin.com/in/m%C3%ADla-votradovec-2a659920/",
            "linkedin",
            "in/míla-votradovec-2a659920",
        ),
        ("https://www.lucielenertova.cz", "link-45deg", "lucielenertova.cz"),
        (
            "https://www.naucmese.cz/kurz/ziskej-praci-v-it",
            "link-45deg",
            "naucmese.cz/kurz/ziskej-praci-v-it",
        ),
        (
            "https://www.youtube.com/@LucieLenertova",
            "youtube",
            "@LucieLenertova",
        ),
        (
            "https://www.youtube.com/channel/UC-W5H6lqLrhJeOwVAW7ktNw",
            "youtube",
            "youtube.com/channel/UC-W5H6lqLrhJeOwVAW7ktNw",
        ),
        (
            "https://x.com/banterCZ",
            "twitter-x",
            "@banterCZ",
        ),
        (
            "https://bsky.app/profile/izatlouk.cz",
            "bluesky",
            "@izatlouk.cz",
        ),
    ],
)
def test_bio_link(url: str, expected_icon: str, expected_text: str):
    markup = str(template_filters.bio_link(url))
    assert markup == (
        f'<a class="icon-link" href="{url}" target="_blank" rel="nofollow noopener noreferrer">'
        f'<span><i class="bi bi-{expected_icon}"></i></span> <span class="icon-link-label">{expected_text}</span></a>'
    )


@pytest.mark.parametrize(
    "value, expected",
    [
        (timedelta(seconds=45), "1 den"),
        (timedelta(seconds=90), "1 den"),
        (timedelta(minutes=150), "1 den"),
        (timedelta(hours=5), "1 den"),
        (timedelta(hours=30), "1 den"),
        (timedelta(days=1), "1 den"),
        (timedelta(days=2), "2 dny"),
        (timedelta(days=5), "5 dní"),
        (timedelta(days=7), "1 týden"),
        (timedelta(days=15), "2 týdny"),
        (timedelta(days=40), "1 měsíc"),
        (timedelta(days=65), "2 měsíce"),
        (timedelta(days=400), "1 rok"),
        (timedelta(days=800), "2 roky"),
        (timedelta(days=2200), "6 let"),
    ],
)
def test_duration(value: timedelta, expected: str):
    assert template_filters.duration(value) == expected


def test_bar_datasets():
    breakdown = {"gh-check": [1, 2], "jobs-box": [0, 3]}

    assert template_filters.bar_datasets(breakdown, ["#111111", "#222222"]) == [
        {"label": "gh-check", "data": [1, 2], "backgroundColor": "#111111"},
        {"label": "jobs-box", "data": [0, 3], "backgroundColor": "#222222"},
    ]


def test_bar_datasets_cycles_colors():
    breakdown = {"a": [1], "b": [2], "c": [3]}
    datasets = template_filters.bar_datasets(breakdown, ["#111111", "#222222"])

    assert [dataset["backgroundColor"] for dataset in datasets] == [
        "#111111",
        "#222222",
        "#111111",
    ]


@pytest.mark.parametrize(
    "name, expected",
    [
        ("ENGETO", "s ENGETO"),
        ("Skillmea", "se Skillmea"),
        ("skillmea", "se skillmea"),
        ("Czechitas", "s Czechitas"),
    ],
)
def test_with_s(name: str, expected: str):
    assert template_filters.with_s(name) == expected


@pytest.mark.parametrize(
    "url, expected",
    [
        ("stories/tomas-novak/", ("stories", "tomas-novak")),
        ("/stories/tomas-novak/", ("stories", "tomas-novak")),
        ("events/66/", ("events", "66")),
        ("club/", ("club", None)),
        ("", ("home", None)),
    ],
)
def test_url_placement(url: str, expected: tuple[str, str | None]):
    assert template_filters.url_placement(url) == expected
