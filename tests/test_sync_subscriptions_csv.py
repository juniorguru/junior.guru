from datetime import date

import pytest

from jg.coop.models.subscription import SubscriptionAudience
from jg.coop.sync.subscriptions_csv import (
    Row,
    classify_marketing_survey_answer,
    classify_referrer,
    get_audience_survey_answer,
    get_created_on,
    get_date,
    get_discord_user_id,
    get_referrer,
    is_active,
    is_club_member,
    is_redacted_row,
    parse_audience_survey_answer,
    parse_campaign,
    parse_referrer,
    parse_signup_survey,
)


@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://junior.guru/", "/"),
        ("https://junior.guru/learn/", "/learn"),
        (
            "https://junior.guru/events/?fbclid=IwAR0WkuqPqg7z6GHW-vEGgWlhgpzcT62qJkarSOrOQTsUjzxRBbSS8RGMw8I",
            "/events",
        ),
        ("https://t.co", "twitter"),
        ("https://t.co/RExQZc2z4V?amp=1", "twitter"),
        ("https://www.linkedin.com/", "linkedin"),
        ("https://l.facebook.com/", "facebook"),
        ("http://m.facebook.com", "facebook"),
        ("android-app://m.facebook.com/", "facebook"),
        ("https://honzajavorek.cz/", "honzajavorek"),
        (
            "https://honzajavorek.cz/blog/tydenni-poznamky-37-prvni-klubovy-sraz/",
            "honzajavorek",
        ),
        ("https://www.youtube.com/", "youtube"),
        ("https://www.google.com", "google"),
        ("https://www.patreon.com/", "other"),
    ],
)
def test_classify_referrer(url, expected):
    assert classify_referrer(url) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Google", "search"),
        ("Youtube", "youtube"),
        ('Youtube videá od "Yablko"', "yablko"),
        ("Cez video od yablka.", "yablko"),
        ("bla bla", "other"),
        ("pres internet a to delsi dobu", "internet"),
        ("Na internetu", "internet"),
        ("Web", "internet"),
        ("Net", "internet"),
        ("Na nete", "internet"),
        ("webtrh.cz", "other"),
        ("Vyhodil mi ho webový prehliadač.", "other"),
        ("Našla jsem příručku.", "search"),
        ("Našel jsem si to sám", "search"),
        ("Z webu redhatu", "other"),
        ("z webu", "internet"),
        ("tip od sestry", "friend"),
        ("Nauč mě IT", "courses"),
        ("známý poslal odkaz", "friend"),
        ("z prieskumu cez AI", "llm"),
        ("od tebe", "friend"),
        ("gemini", "llm"),
        ("AI", "llm"),
        ("AI gemini", "llm"),
        ("Chat gpt", "llm"),
        ("Perplexity", "llm"),
        ("Chat GPT", "llm"),
        ("od Lucie Tvrdíkové", "friend"),
        ("Dotaz na Claude (Sonnet 4.5)", "llm"),
        ("Pres perplexity", "llm"),
        ("ChatGPT mi doporučil junior.guru", "llm"),
        ("IG", "instagram"),
        ("instagram", "instagram"),
        ("Instagram", "instagram"),
        ("insta", "instagram"),
        ("tiktok", "tiktok"),
        ("TikTok", "tiktok"),
    ],
)
def test_classify_marketing_survey_answer(text, expected):
    assert classify_marketing_survey_answer(text) == expected


@pytest.mark.parametrize(
    "row, expected",
    [
        (
            {
                "Name": "N/A",
                "Email": "N/A",
                "Plan": "Členství v klubu",
                "Price (CZK)": "N/A",
                "Expiration Date": "N/A",
                "Reason": "",
                "Feedback": "",
            },
            True,
        ),
        (
            {
                "Name": "Aleš Novák",
                "Email": "alesnovak@example.com",
                "Plan": "Členství v klubu",
                "Price (CZK)": "299.00",
                "Expiration Date": "2025-02-23",
                "Reason": "Other",
                "Feedback": "",
            },
            False,
        ),
    ],
)
def test_is_redacted_row(row: Row, expected: bool):
    assert is_redacted_row(row) is expected


@pytest.mark.parametrize(
    "row, expected",
    [
        ({"Expiration Date": "2025-03-18"}, date(2025, 3, 18)),
        ({"Date": "2025-03-18"}, date(2025, 3, 18)),
        ({"Expiration Date": ""}, None),
        ({"Date": ""}, None),
        ({"Expiration Date": "N/A"}, None),
        ({"Date": "N/A"}, None),
    ],
)
def test_get_date(row: Row, expected: date | None):
    assert get_date(row) == expected


@pytest.mark.parametrize(
    "subscriptions, expected",
    [
        ([], False),
        ([{"active": False}], False),
        ([{"active": False}, {"active": True}], True),
    ],
)
def test_is_active(subscriptions: list[dict], expected: bool):
    assert is_active({"subscriptions": subscriptions}) is expected


@pytest.mark.parametrize(
    "tracking_params, expected",
    [
        (None, None),
        ({}, None),
        ({"utm_source": "juniorguru"}, None),
        ({"referrer": ""}, None),
        ({"referrer": "https://junior.guru/"}, "https://junior.guru/"),
    ],
)
def test_get_referrer(tracking_params: dict | None, expected: str | None):
    assert get_referrer({"trackingParams": tracking_params}) == expected


def test_get_created_on():
    member = {"orders": [{"createdAt": 1700000000}, {"createdAt": 1600000000}]}

    assert get_created_on(member) == date(2020, 9, 13)


MEMBER = {
    "id": "123",
    "fullName": "Jane Doe",
    "email": "jane@example.com",
    "totalSpendCents": 12345,
    "trackingParams": {"referrer": "https://junior.guru/learn/"},
    "subscriptions": [{"active": True, "plan": {"name": "Členství v klubu"}}],
    "orders": [{"createdAt": 1600000000}],
}


def test_parse_referrer_internal():
    assert parse_referrer(MEMBER) == {
        "account_id": 123,
        "account_name": "Jane Doe",
        "account_email": "jane@example.com",
        "account_total_spend": 124,
        "created_on": date(2020, 9, 13),
        "url": "https://junior.guru/learn/",
        "path": "/learn",
    }


def test_parse_referrer_external():
    member = MEMBER | {"trackingParams": {"referrer": "https://www.google.com/"}}

    assert parse_referrer(member)["type"] == "google"


@pytest.mark.parametrize(
    "changes",
    [
        {"subscriptions": [{"active": False}]},
        {"trackingParams": {}},
    ],
)
def test_parse_referrer_skipped(changes: dict):
    assert parse_referrer(MEMBER | changes) is None


def test_parse_campaign():
    member = MEMBER | {
        "trackingParams": {"utm_source": "jobs-detail", "utm_medium": "web"}
    }

    assert parse_campaign(member) == {
        "account_id": 123,
        "account_total_spend": 124,
        "created_on": date(2020, 9, 13),
        "utm_source": "jobs-detail",
        "utm_medium": "web",
        "utm_campaign": None,
    }


def test_parse_campaign_keeps_inactive_members():
    member = MEMBER | {
        "subscriptions": [{"active": False, "plan": {"name": "Členství v klubu"}}],
        "trackingParams": {"utm_source": "test"},
    }

    assert parse_campaign(member)["utm_source"] == "test"


@pytest.mark.parametrize(
    "changes",
    [
        {"trackingParams": None},
        {"trackingParams": {"referrer": "https://junior.guru/club/"}},
        {"trackingParams": {"utm_medium": "email"}},
        {"trackingParams": {"utm_source": ""}},
        {"trackingParams": {"utm_source": "test"}, "orders": []},
        {"trackingParams": {"utm_source": "test"}, "subscriptions": []},
        {
            "trackingParams": {"utm_source": "test"},
            "subscriptions": [{"active": True, "plan": {"name": "Tarif „Partner“"}}],
        },
    ],
)
def test_parse_campaign_skipped(changes: dict):
    assert parse_campaign(MEMBER | changes) is None


@pytest.mark.parametrize(
    "plan_names, expected",
    [
        ([], False),
        (["Členství v klubu"], True),
        (["Roční členství v klubu, starousedlíci 2022–2026"], True),
        (["Tarif „Partner“"], False),
        (["Mentoring „CoreSkill“"], False),
        (["Partnerství", "Členství v klubu"], True),
    ],
)
def test_is_club_member(plan_names: list[str], expected: bool):
    member = {"subscriptions": [{"plan": {"name": name}} for name in plan_names]}

    assert is_club_member(member) is expected


@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "Učím se tvořit software a hledám první práci v IT",
            SubscriptionAudience.JOB_SEEKER,
        ),
        (
            "Tvořím software s AI, ale chci tomu rozumět víc do hloubky",
            SubscriptionAudience.AI_BUILDER,
        ),
        (
            "Software tvořím už dlouho a přicházím radit ostatním",
            SubscriptionAudience.MENTOR,
        ),
        ("Něco jiného", SubscriptionAudience.OTHER),
        (
            "Učím se tvořit software a hledám první práci v\u00a0IT",
            SubscriptionAudience.JOB_SEEKER,
        ),
        (
            "Tvořím software s\u00a0AI, ale chci tomu rozumět víc do hloubky",
            SubscriptionAudience.AI_BUILDER,
        ),
        ("  Něco jiného \n", SubscriptionAudience.OTHER),
        ("Hledám práci", None),
        ("", None),
    ],
)
def test_parse_audience_survey_answer(text, expected):
    assert parse_audience_survey_answer(text) == expected


@pytest.mark.parametrize(
    "row, expected",
    [
        ({"Co tě přivádí do klubu?": "Něco jiného"}, "Něco jiného"),
        ({"Co\u00a0tě přivádí do\u00a0klubu? ": "Něco jiného"}, "Něco jiného"),
        ({"Co tě přivádí do klubu?": ""}, None),
        ({"Full Name": "Jan"}, None),
    ],
)
def test_get_audience_survey_answer(row, expected):
    assert get_audience_survey_answer(row) == expected


@pytest.mark.parametrize(
    "row, expected",
    [
        ({"Discord User ID": "802884611822583818"}, 802884611822583818),
        ({"Discord User ID": " 802884611822583818 "}, 802884611822583818),
        ({"Discord User ID": ""}, None),
        ({"Full Name": "Jan"}, None),
    ],
)
def test_get_discord_user_id(row, expected):
    assert get_discord_user_id(row) == expected


def signup_survey_row(**columns: str) -> Row:
    return {
        "Memberful ID": "123",
        "Full Name": "Jana Nováková",
        "Email": "jana@example.com",
        "Created at": "2026-12-14",
        "Discord User ID": "42",
        "Jak ses dozvěděl(a) o junior.guru?": "",
    } | columns


def test_parse_signup_survey_both_answers():
    row = signup_survey_row(
        **{
            "Jak ses dozvěděl(a) o junior.guru?": "Z podcastu",
            "Co tě přivádí do klubu?": "Něco jiného",
        }
    )

    assert parse_signup_survey(row, 299) == {
        "account_id": 123,
        "account_name": "Jana Nováková",
        "account_email": "jana@example.com",
        "account_total_spend": 299,
        "created_on": date(2026, 12, 14),
        "discord_user_id": 42,
        "marketing_value": "Z podcastu",
        "marketing_type": "podcasts",
        "audience_value": "Něco jiného",
        "audience_type": SubscriptionAudience.OTHER,
    }


def test_parse_signup_survey_only_audience():
    row = signup_survey_row(**{"Co tě přivádí do klubu?": "Něco jiného"})
    survey = parse_signup_survey(row, 0)

    assert (survey["marketing_value"], survey["marketing_type"]) == (None, None)


def test_parse_signup_survey_only_marketing():
    row = signup_survey_row(**{"Jak ses dozvěděl(a) o junior.guru?": "Z podcastu"})
    survey = parse_signup_survey(row, 0)

    assert (survey["audience_value"], survey["audience_type"]) == (None, None)


def test_parse_signup_survey_unknown_audience_keeps_text():
    row = signup_survey_row(**{"Co tě přivádí do klubu?": "Hledám práci"})
    survey = parse_signup_survey(row, 0)

    assert (survey["audience_value"], survey["audience_type"]) == (
        "Hledám práci",
        None,
    )


def test_parse_signup_survey_no_answers():
    assert parse_signup_survey(signup_survey_row(), 0) is None
