from datetime import date
from types import SimpleNamespace

import pytest

from jg.coop.sync.marketing_surveys_report import (
    SurveyReport,
    format_embed_description,
    format_member,
    merge_survey_answers,
)


def answer(account_id: int, created_on: date, **kwargs) -> SimpleNamespace:
    return SimpleNamespace(
        account_id=account_id,
        account_name=f"Member {account_id}",
        created_on=created_on,
        discord_user_id=kwargs.pop("discord_user_id", None),
        **kwargs,
    )


def test_merge_survey_answers_both_questions_make_one_report():
    marketing = [answer(1, date(2026, 12, 14), type="courses", value="cez engeto")]
    audience = [answer(1, date(2026, 12, 14), type="ai_builder", discord_user_id=42)]

    assert merge_survey_answers(marketing, audience) == [
        SurveyReport(
            account_id=1,
            account_name="Member 1",
            created_on=date(2026, 12, 14),
            discord_user_id=42,
            marketing_type="courses",
            marketing_value="cez engeto",
            audience_type="ai_builder",
        )
    ]


def test_merge_survey_answers_only_marketing():
    marketing = [answer(1, date(2026, 12, 14), type="courses", value="cez engeto")]

    assert merge_survey_answers(marketing, []) == [
        SurveyReport(
            account_id=1,
            account_name="Member 1",
            created_on=date(2026, 12, 14),
            discord_user_id=None,
            marketing_type="courses",
            marketing_value="cez engeto",
            audience_type=None,
        )
    ]


def test_merge_survey_answers_only_audience():
    audience = [answer(1, date(2026, 12, 14), type="mentor")]

    assert merge_survey_answers([], audience) == [
        SurveyReport(
            account_id=1,
            account_name="Member 1",
            created_on=date(2026, 12, 14),
            discord_user_id=None,
            marketing_type=None,
            marketing_value=None,
            audience_type="mentor",
        )
    ]


def test_merge_survey_answers_sorts_by_created_on():
    marketing = [answer(1, date(2026, 12, 14), type="friend", value="kamarád")]
    audience = [answer(2, date(2026, 12, 10), type="other")]

    reports = merge_survey_answers(marketing, audience)

    assert [report.account_id for report in reports] == [2, 1]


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
