import pytest

from jg.coop.sync.marketing_surveys_report import (
    format_embed_description,
    format_member,
)


def test_format_embed_description_without_audience():
    assert (
        format_embed_description("courses", "cez engeto", None)
        == "**Odkud:** `COURSES`\n> cez engeto\n"
    )


def test_format_embed_description_with_audience():
    assert (
        format_embed_description("courses", "cez engeto", "ai_builder")
        == "**Odkud:** `COURSES`\n> cez engeto\n**Kdo:** `AI_BUILDER`\n"
    )


def test_format_embed_description_only_audience():
    assert (
        format_embed_description(None, None, "ai_builder") == "**Kdo:** `AI_BUILDER`\n"
    )


@pytest.mark.parametrize(
    "user_mention, discord_user_id, expected",
    [
        ("<@42>", 42, "<@42>"),
        (None, 42, "<@42>"),
        (None, None, "**Member 1**"),
    ],
)
def test_format_member(user_mention, discord_user_id, expected):
    assert format_member(user_mention, discord_user_id, "Member 1") == expected
