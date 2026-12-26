import pytest

from jg.coop.models.candidate import (
    Candidate,
    Tag,
    TagType,
    get_candidates_filters,
)
from jg.coop.models.club import ClubUser

from testing_utils import prepare_test_db


@pytest.fixture
def test_db():
    yield from prepare_test_db([ClubUser, Candidate])


def create_candidate(**kwargs):
    return Candidate.create(
        github_username=kwargs.get("github_username", "alice"),
        github_url=kwargs.get("github_url", "https://github.com/alice"),
        name=kwargs.get("name", "Alice"),
        avatar_url=kwargs.get("avatar_url", "https://avatars.example.com/alice.png"),
        avatar_is_default=kwargs.get("avatar_is_default", False),
        has_feminine_name=kwargs.get("has_feminine_name", False),
        is_ready=kwargs.get("is_ready", True),
        is_member=kwargs.get("is_member", False),
        secondary_school=kwargs.get("secondary_school"),
        university=kwargs.get("university"),
        skills=kwargs.get("skills", []),
        languages=kwargs.get("languages", []),
    )


@pytest.mark.parametrize(
    "secondary_school, university, expected",
    (
        (None, None, ""),
        ("it", None, "IT střední"),
        ("math", None, "matematická střední"),
        ("non_it", None, "střední"),
        (None, "it", "IT vysoká"),
        (None, "math", "matematická vysoká"),
        ("it", "math", "IT střední, matematická vysoká"),
        ("it", "electro", "IT střední, elektro vysoká"),
        ("non_it", "it", "IT vysoká"),
        ("math", "it", "IT vysoká"),
        ("electro", "it", "IT vysoká"),
    ),
)
def test_school_text(test_db, secondary_school, university, expected):
    candidate = create_candidate(
        secondary_school=secondary_school, university=university
    )

    assert candidate.school_text == expected


@pytest.mark.parametrize(
    "secondary_school,university",
    (
        ("unexpected", None),
        (None, "unexpected"),
    ),
)
def test_school_text_raises_key_error_for_unknown_prefix(
    test_db, secondary_school, university
):
    candidate = create_candidate(
        secondary_school=secondary_school, university=university
    )

    with pytest.raises(KeyError):
        _ = candidate.school_text


def test_get_candidates_filters():
    filters = get_candidates_filters(
        {"skill": [Tag(slug="python", type=TagType.SKILL)]},
        [Tag(slug="brno", type=TagType.LOCATION)],
    )

    assert [
        (filter.heading, filter.icon, filter.selectable_slugs)
        for filter in filters.values()
    ] == [
        ("Místo", "geo-alt", ["brno"]),
        ("Zaměření", "tools", ["python"]),
        ("Jazyky", "chat-dots", []),
    ]


def test_get_candidates_filters_tags_are_not_fixed():
    filters = get_candidates_filters({}, [Tag(slug="brno", type=TagType.LOCATION)])

    assert [(tag.name, tag.is_fixed) for tag in filters["location"].tags] == [
        ("#brno", False)
    ]


def test_tags_by_type_has_unique_tags_sorted_by_slug(test_db):
    create_candidate(skills=["Python", "Java"], languages=["čeština"])
    create_candidate(
        github_username="bob", name="Bob", skills=["Java", "CSS"], languages=[]
    )

    assert {
        type: [tag.slug for tag in tags]
        for type, tags in Candidate.tags_by_type().items()
    } == {
        "language": ["cestina"],
        "location": ["kdekoliv"],
        "skill": ["css", "java", "python"],
    }
