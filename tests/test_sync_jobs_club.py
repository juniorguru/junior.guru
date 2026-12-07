from collections import namedtuple

import pytest

from jg.coop.lib.location import REGIONS
from jg.coop.sync.jobs_club import (
    REGION_ABBREVIATIONS,
    TAGS_MAPPING,
    THREAD_NAME_MAX_LENGTH,
    ForumTagName,
    get_company_web_name,
    get_forum_tags,
    get_thread_name,
)


StubForumTag = namedtuple("ForumTag", ["name"])


@pytest.mark.parametrize(
    "tag", ["ai", "agenticengineering", "buildingai", "vibecoding"]
)
def test_get_forum_tags_generalizes_ai(tag):
    forum_tags = [StubForumTag("AI"), StubForumTag("Python")]

    assert get_forum_tags(TAGS_MAPPING, forum_tags, [tag, "python"]) == forum_tags


def test_get_forum_tags_deduplicates_before_applying_limit():
    forum_tags = [
        StubForumTag(name)
        for name in ["AI", "C & C++", "HTML & CSS", "Java & Kotlin", "Python", "PHP"]
    ]
    tech_tags = [
        "ai",
        "agenticengineering",
        "buildingai",
        "vibecoding",
        "c",
        "cpp",
        "html",
        "css",
        "java",
        "kotlin",
        "python",
        "php",
    ]

    assert get_forum_tags(TAGS_MAPPING, forum_tags, tech_tags) == forum_tags[:5]


@pytest.mark.parametrize(
    "company_url, expected",
    [
        ("https://www.descartes.com/", "descartes.com"),
        ("https://junior.guru", "junior.guru"),
        ("junior.guru", "junior.guru"),
    ],
)
def test_get_company_web_name(company_url: str, expected: str) -> None:
    assert get_company_web_name(company_url) == expected


def test_get_forum_tags():
    mapping = {
        "javascript": ForumTagName.javascript,
        "php": ForumTagName.php,
        "python": ForumTagName.python,
    }
    forum_tags = [
        StubForumTag(ForumTagName.javascript),
        StubForumTag(ForumTagName.php),
        StubForumTag(ForumTagName.python),
    ]
    tech_tags = ["javascript", "php", "python"]

    assert set(get_forum_tags(mapping, forum_tags, tech_tags)) == {
        StubForumTag(ForumTagName.javascript),
        StubForumTag(ForumTagName.php),
        StubForumTag(ForumTagName.python),
    }


def test_get_forum_tags_for_unmapped_tech_tags():
    mapping = {
        "javascript": ForumTagName.javascript,
        "php": ForumTagName.php,
        "python": ForumTagName.python,
    }
    forum_tags = [
        StubForumTag(ForumTagName.javascript),
        StubForumTag(ForumTagName.php),
        StubForumTag(ForumTagName.python),
    ]
    tech_tags = ["javascript", "php", "python", "ruby", "csharp"]

    assert set(get_forum_tags(mapping, forum_tags, tech_tags)) == {
        StubForumTag(ForumTagName.javascript),
        StubForumTag(ForumTagName.php),
        StubForumTag(ForumTagName.python),
    }


def test_get_forum_tags_when_some_forum_tags_are_missing_on_discord():
    mapping = {
        "javascript": ForumTagName.javascript,
        "php": ForumTagName.php,
        "python": ForumTagName.python,
    }
    forum_tags = [
        StubForumTag(ForumTagName.javascript),
        StubForumTag(ForumTagName.php),
    ]
    tech_tags = ["javascript", "php", "python"]

    assert set(get_forum_tags(mapping, forum_tags, tech_tags)) == {
        StubForumTag(ForumTagName.javascript),
        StubForumTag(ForumTagName.php),
    }


def test_get_forum_tags_deals_correctly_with_str_conversion():
    mapping = {
        "javascript": ForumTagName.javascript,
        "php": ForumTagName.php,
    }
    forum_tags = [
        StubForumTag("JavaScript"),
        StubForumTag("PHP"),
    ]
    tech_tags = ["javascript", "php", "python"]

    assert set(get_forum_tags(mapping, forum_tags, tech_tags)) == {
        StubForumTag(ForumTagName.javascript),
        StubForumTag(ForumTagName.php),
    }


@pytest.mark.parametrize(
    "tech_tags, expected",
    [
        (
            ["javascript", "php", "python"],
            {
                StubForumTag(ForumTagName.javascript),
                StubForumTag(ForumTagName.php),
                StubForumTag(ForumTagName.python),
            },
        ),
        (
            ["javascript", "php", "python", "ruby", "csharp"],
            {
                StubForumTag(ForumTagName.javascript),
                StubForumTag(ForumTagName.php),
                StubForumTag(ForumTagName.python),
            },
        ),
        (
            ["javascript", "php", "database", "testing"],
            {
                StubForumTag(ForumTagName.javascript),
                StubForumTag(ForumTagName.php),
                StubForumTag(ForumTagName.testing),
            },
        ),
        (
            ["javascript", "php", "testing", "database"],
            {
                StubForumTag(ForumTagName.javascript),
                StubForumTag(ForumTagName.php),
                StubForumTag(ForumTagName.testing),
            },
        ),
        (
            ["javascript", "php", "database", "python", "testing"],
            {
                StubForumTag(ForumTagName.javascript),
                StubForumTag(ForumTagName.php),
                StubForumTag(ForumTagName.python),
            },
        ),
        (
            ["javascript", "php", "python", "ruby", "csharp", "database", "testing"],
            {
                StubForumTag(ForumTagName.javascript),
                StubForumTag(ForumTagName.php),
                StubForumTag(ForumTagName.python),
            },
        ),
    ],
)
def test_get_forum_tags_outputs_max_tags(
    tech_tags: list[str], expected: set[StubForumTag]
):
    mapping = {
        "databases": ForumTagName.database,
        "javascript": ForumTagName.javascript,
        "php": ForumTagName.php,
        "python": ForumTagName.python,
        "ruby": ForumTagName.ruby,
        "swift": ForumTagName.swift,
        "testing": ForumTagName.testing,
    }
    forum_tags = [
        StubForumTag(ForumTagName.database),
        StubForumTag(ForumTagName.javascript),
        StubForumTag(ForumTagName.php),
        StubForumTag(ForumTagName.python),
        StubForumTag(ForumTagName.ruby),
        StubForumTag(ForumTagName.swift),
        StubForumTag(ForumTagName.testing),
    ]
    dispensables = [ForumTagName.database, ForumTagName.testing]

    assert (
        set(
            get_forum_tags(
                mapping,
                forum_tags,
                tech_tags,
                limit=3,
                dispensables=dispensables,
            )
        )
        == expected
    )


def test_region_abbreviations_cover_all_regions():
    assert set(REGION_ABBREVIATIONS) == set(REGIONS)


def test_region_abbreviations_are_unique():
    assert len(set(REGION_ABBREVIATIONS.values())) == len(REGION_ABBREVIATIONS)


@pytest.mark.parametrize(
    "regions, remote, expected",
    [
        ([], False, "Analytics Engineer"),
        (["Praha"], False, "Analytics Engineer · PHA"),
        (["Brno", "Praha"], False, "Analytics Engineer · BR, PHA"),
        ([], True, "Analytics Engineer · remote"),
        (["Košice", "Bratislava"], True, "Analytics Engineer · BA, KE, remote"),
    ],
)
def test_get_thread_name(regions: list[str], remote: bool, expected: str):
    assert get_thread_name("Analytics Engineer", regions, remote) == expected


def test_get_thread_name_shortens_title_to_fit_locations():
    title = " ".join(["Junior"] * 30)
    name = get_thread_name(title, ["Praha", "Brno"], True)

    assert len(name) <= THREAD_NAME_MAX_LENGTH
    assert name.endswith("… · BR, PHA, remote")


def test_get_thread_name_ignores_unknown_regions():
    assert get_thread_name("Tester", ["Vídeň"], False) == "Tester"
