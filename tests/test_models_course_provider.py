from collections.abc import Generator

import pytest

from jg.coop.models.base import SqliteDatabase
from jg.coop.models.course_provider import CourseProvider, CourseProviderGroup
from jg.coop.models.partner import Partner
from jg.coop.models.sponsor import Sponsor

from testing_utils import (
    prepare_course_provider_data,
    prepare_organization_data,
    prepare_test_db,
)


def create_course_provider(id: int, **kwargs) -> CourseProvider:
    return CourseProvider.create(**prepare_course_provider_data(id, **kwargs))


def create_sponsor(slug: str, **kwargs) -> Sponsor:
    return Sponsor.create(**prepare_organization_data(slug, **kwargs))


def create_partner(slug: str, **kwargs) -> Partner:
    return Partner.create(**prepare_organization_data(slug, **kwargs))


@pytest.fixture
def test_db() -> Generator[SqliteDatabase]:
    yield from prepare_test_db([CourseProvider, Sponsor, Partner])


def test_organization_cz_business_id(test_db: SqliteDatabase):
    cp = create_course_provider(1, slug="xyz", cz_business_id=123)
    create_sponsor("banana", cz_business_id=789)
    sponsor = create_sponsor("apple", cz_business_id=123)
    create_sponsor("orange", cz_business_id=456)

    assert cp.organization == sponsor


def test_organization_cz_business_id_no_match(test_db: SqliteDatabase):
    cp = create_course_provider(1, slug="xyz", cz_business_id=999)
    create_sponsor("banana", cz_business_id=789)
    create_sponsor("apple", cz_business_id=123)
    create_sponsor("orange", cz_business_id=456)

    assert cp.organization is None


def test_organization_sk_business_id(test_db: SqliteDatabase):
    cp = create_course_provider(1, slug="xyz", sk_business_id=123)
    create_sponsor("banana", sk_business_id=789)
    sponsor = create_sponsor("apple", sk_business_id=123)
    create_sponsor("orange", sk_business_id=456)

    assert cp.organization == sponsor


def test_organization_sk_business_id_no_match(test_db: SqliteDatabase):
    cp = create_course_provider(1, slug="xyz", sk_business_id=999)
    create_sponsor("banana", sk_business_id=789)
    create_sponsor("apple", sk_business_id=123)
    create_sponsor("orange", sk_business_id=456)

    assert cp.organization is None


def test_organization_slug(test_db: SqliteDatabase):
    cp = create_course_provider(1, slug="apple")
    create_sponsor("banana")
    sponsor = create_sponsor("apple")
    create_sponsor("orange")

    assert cp.organization == sponsor


def test_organization_slug_no_match(test_db: SqliteDatabase):
    cp = create_course_provider(1, slug="xyz")
    create_sponsor("banana")
    create_sponsor("apple")
    create_sponsor("orange")

    assert cp.organization is None


def test_organization_cz_business_id_trumps_sk_business_id(test_db: SqliteDatabase):
    cp = create_course_provider(1, slug="xyz", cz_business_id=123, sk_business_id=789)
    sponsor = create_sponsor("cz", cz_business_id=123, sk_business_id=123)
    create_sponsor("sk", cz_business_id=789, sk_business_id=789)

    assert cp.organization == sponsor


def test_organization_cz_business_id_trumps_slug(test_db: SqliteDatabase):
    cp = create_course_provider(1, slug="sk", cz_business_id=123)
    sponsor = create_sponsor("cz", cz_business_id=123)
    create_sponsor("sk", cz_business_id=789)

    assert cp.organization == sponsor


def test_organization_sk_business_id_trumps_slug(test_db: SqliteDatabase):
    cp = create_course_provider(1, slug="sk", sk_business_id=789)
    create_sponsor("cz", sk_business_id=123)
    sponsor = create_sponsor("sk", sk_business_id=789)

    assert cp.organization == sponsor


def test_organization_slug_decides_if_cz_business_ids_are_equal(
    test_db: SqliteDatabase,
):
    cp = create_course_provider(1, slug="apple", cz_business_id=123)
    sponsor = create_sponsor("apple", cz_business_id=123)
    create_sponsor("banana", cz_business_id=123)

    assert cp.organization == sponsor


def test_organization_slug_decides_if_sk_business_ids_are_equal(
    test_db: SqliteDatabase,
):
    cp = create_course_provider(1, slug="apple", sk_business_id=123)
    sponsor = create_sponsor("apple", sk_business_id=123)
    create_sponsor("banana", sk_business_id=123)

    assert cp.organization == sponsor


def test_group_others(test_db: SqliteDatabase):
    cp = create_course_provider(1)

    assert cp.group == CourseProviderGroup.OTHERS


def test_group_partner(test_db: SqliteDatabase):
    create_partner("banana", cz_business_id=111)
    cp = create_course_provider(1, cz_business_id=111)

    assert cp.group == CourseProviderGroup.PARTNERS


def test_group_sponsor_highlighted(test_db: SqliteDatabase):
    create_sponsor("banana", cz_business_id=111)
    cp = create_course_provider(1, cz_business_id=111)

    assert cp.group == CourseProviderGroup.HIGHLIGHTED


def test_group_graveyard(test_db: SqliteDatabase):
    cp = create_course_provider(1, is_gone=True)

    assert cp.group == CourseProviderGroup.GRAVEYARD


def test_grouping(test_db: SqliteDatabase):
    create_partner("banana", cz_business_id=111)
    cp1 = create_course_provider(1, cz_business_id=111)

    create_sponsor("pear", cz_business_id=222)
    cp2 = create_course_provider(2, name="Pear", cz_business_id=222)

    cp3 = create_course_provider(3, name="Avocado", cz_business_id=333)

    create_sponsor("peach", cz_business_id=444)
    cp4 = create_course_provider(4, cz_business_id=444)

    assert CourseProvider.grouping() == [
        (CourseProviderGroup.HIGHLIGHTED, [cp2, cp4]),
        (CourseProviderGroup.PARTNERS, [cp1]),
        (CourseProviderGroup.OTHERS, [cp3]),
    ]


def test_listing_sorts_alphabetically(test_db: SqliteDatabase):
    cp1 = create_course_provider(1, name="Cool Courses")
    cp2 = create_course_provider(2, name="Awesome Courses")
    cp3 = create_course_provider(3, name="Wonderful Courses")

    assert list(CourseProvider.listing()) == [cp2, cp1, cp3]


def test_listing_sorts_alphabetically_czech(test_db: SqliteDatabase):
    cp1 = create_course_provider(1, name="Cool Courses")
    cp2 = create_course_provider(2, name="Awesome Courses")
    cp3 = create_course_provider(3, name="Wonderful Courses")
    cp4 = create_course_provider(4, name="České Kurzy")

    assert list(CourseProvider.listing()) == [cp2, cp1, cp4, cp3]


def test_listing_sorts_alphabetically_case_insensitive(test_db: SqliteDatabase):
    cp1 = create_course_provider(1, name="Cool Courses")
    cp2 = create_course_provider(2, name="awesome Courses")
    cp3 = create_course_provider(3, name="Wonderful Courses")
    cp4 = create_course_provider(4, name="zzz Courses")

    assert list(CourseProvider.listing()) == [cp2, cp1, cp3, cp4]


def test_to_json_ld(test_db: SqliteDatabase):
    cp = create_course_provider(
        1, name="Cool Courses", slug="cool", url="https://cool.example.com"
    )

    assert cp.to_json_ld() == {
        "@type": "EducationalOrganization",
        "mainEntityOfPage": "https://junior.guru/courses/cool/",
        "name": "Cool Courses",
        "url": "https://cool.example.com",
    }


def test_to_json_ld_logo(test_db: SqliteDatabase):
    cp = create_course_provider(1, slug="xyz", cz_business_id=123)
    create_sponsor("xyz", cz_business_id=123, logo_path="logos/xyz.svg")

    assert cp.to_json_ld()["logo"] == "https://junior.guru/static/logos/xyz.svg"


def test_to_json_ld_companies(test_db: SqliteDatabase):
    cp = create_course_provider(
        1,
        name="Cool Courses",
        cz_business_id=123,
        cz_name="Cool s.r.o.",
        sk_business_id=456,
        sk_name="Cool SK s.r.o.",
    )

    assert cp.to_json_ld()["subOrganization"] == [
        {
            "@type": "Organization",
            "address": {"@type": "PostalAddress", "addressCountry": "CZ"},
            "identifier": {
                "@type": "PropertyValue",
                "propertyID": "IČO",
                "value": "123",
            },
            "legalName": "Cool s.r.o.",
        },
        {
            "@type": "Organization",
            "address": {"@type": "PostalAddress", "addressCountry": "SK"},
            "identifier": {
                "@type": "PropertyValue",
                "propertyID": "IČO",
                "value": "456",
            },
            "legalName": "Cool SK s.r.o.",
        },
    ]


def test_to_json_ld_companies_legal_name_fallback(test_db: SqliteDatabase):
    cp = create_course_provider(1, name="Cool Courses", sk_business_id=456)
    company = cp.to_json_ld()["subOrganization"][0]

    assert company["legalName"] == "Cool Courses"


def test_to_json_ld_no_companies(test_db: SqliteDatabase):
    cp = create_course_provider(1)

    assert "subOrganization" not in cp.to_json_ld()


def test_student_pass_checkout_url(test_db: SqliteDatabase):
    cp = create_course_provider(1, slug="czechitas", student_pass=True)

    assert cp.student_pass_checkout_url == (
        "https://juniorguru.memberful.com/checkout?plan=143775"
        "&coupon=KURZCZECHITAS&utm_source=student_pass&utm_medium=web"
        "&utm_campaign=course-czechitas"
    )


def test_student_pass_listing(test_db: SqliteDatabase):
    create_course_provider(1, slug="abc", student_pass=True)
    create_course_provider(2, slug="def")
    create_course_provider(3, slug="ghi", student_pass=True, is_gone=True)

    assert [cp.slug for cp in CourseProvider.student_pass_listing()] == ["abc"]


def test_student_pass_absolute_url(test_db: SqliteDatabase):
    cp = create_course_provider(1, slug="czechitas", student_pass=True)

    assert cp.student_pass_absolute_url == "https://junior.guru/club/czechitas/"


def test_student_pass_page_url(test_db: SqliteDatabase):
    cp = create_course_provider(1, slug="czechitas", student_pass=True)

    assert cp.student_pass_page_url == "club/czechitas.jinja"


def test_logo_path(test_db: SqliteDatabase, tmp_path, monkeypatch):
    monkeypatch.setattr("jg.coop.models.course_provider.IMAGES_DIR", tmp_path)
    (tmp_path / "logos").mkdir()
    (tmp_path / "logos" / "czechitas.svg").write_text("<svg></svg>")
    cp = create_course_provider(1, slug="czechitas")

    assert cp.logo_path == "logos/czechitas.svg"


def test_logo_path_missing(test_db: SqliteDatabase, tmp_path, monkeypatch):
    monkeypatch.setattr("jg.coop.models.course_provider.IMAGES_DIR", tmp_path)
    cp = create_course_provider(1, slug="czechitas")

    assert cp.logo_path is None
