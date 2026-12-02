import pytest
from pydantic import ValidationError

from jg.coop.lib.memberful import student_pass_coupon_code
from jg.coop.sync.course_providers import (
    TITLE_LENGTH_SEO_LIMIT,
    YAML_DIR_PATH,
    CourseProviderConfig,
    check_student_pass_logo,
    compile_page_description,
    compile_page_lead,
    compile_page_title,
    find_logo_path,
)


def test_compile_page_title():
    assert compile_page_title("robot_dreams") == (
        "robot_dreams: recenze a zkušenosti absolventů"
    )


def test_compile_page_title_long_name():
    name = "Webařce pod rukou (Magdaléna Boušková)"

    assert compile_page_title(name) == f"{name}: recenze"


@pytest.mark.parametrize(
    "name",
    [
        "Software Development Academy",
        "Webařce pod rukou (Magdaléna Boušková)",
        "Hackni svou budoucnost (David Šetek)",
    ],
)
def test_compile_page_title_fits_limit(name: str):
    assert len(compile_page_title(name)) <= TITLE_LENGTH_SEO_LIMIT


def test_compile_page_title_too_long():
    with pytest.raises(ValueError):
        compile_page_title("x" * TITLE_LENGTH_SEO_LIMIT)


def test_compile_page_description():
    assert compile_page_description("Engeto") == (
        "Recenze a zkušenosti absolventů Engeto. "
        "Vyplatí se? Je to vhodné jako rekvalifikace?"
    )


def test_compile_page_description_extra_questions():
    assert compile_page_description("Czechitas", ["Co Digitální akademie?"]) == (
        "Recenze a zkušenosti absolventů Czechitas. "
        "Vyplatí se? Je to vhodné jako rekvalifikace? Co Digitální akademie?"
    )


def test_compile_page_lead_mentions_recenze():
    assert "recenze" in compile_page_lead("Engeto")


@pytest.mark.parametrize(
    "slug", sorted(path.stem for path in YAML_DIR_PATH.glob("*.yml"))
)
def test_slug_fits_coupon_code(slug: str):
    """Memberful coupon codes allow only letters and digits"""
    assert student_pass_coupon_code(slug).isalnum()


def test_config_student_pass_requires_brand_color():
    with pytest.raises(ValidationError, match="brand_color"):
        CourseProviderConfig(name="X", url="https://example.com", student_pass=True)


def test_config_student_pass_with_brand_color():
    config = CourseProviderConfig(
        name="X", url="https://example.com", student_pass=True, brand_color="#1e7ff5"
    )

    assert config.brand_color == "#1e7ff5"


def test_config_brand_color_optional_without_student_pass():
    config = CourseProviderConfig(name="X", url="https://example.com")

    assert config.brand_color is None


def test_config_brand_color_allowed_without_student_pass():
    config = CourseProviderConfig(
        name="X", url="https://example.com", brand_color="#1e7ff5"
    )

    assert config.brand_color == "#1e7ff5"


@pytest.mark.parametrize("brand_color", ["1e7ff5", "#1e7ff", "#1E7FF5", "blue"])
def test_config_brand_color_invalid(brand_color: str):
    with pytest.raises(ValidationError, match="brand_color"):
        CourseProviderConfig(
            name="X", url="https://example.com", brand_color=brand_color
        )


@pytest.mark.parametrize(
    "logo_filenames, expected",
    [
        (["engeto.svg", "czechitas.svg"], "logos/engeto.svg"),
        (["engeto.png"], "logos/engeto.png"),
        (["engeto.png", "engeto.svg"], "logos/engeto.svg"),
        (["czechitas.svg", "engeto.jpg"], None),
        ([], None),
    ],
)
def test_find_logo_path(logo_filenames: list[str], expected: str | None):
    assert find_logo_path("engeto", logo_filenames) == expected


def test_check_student_pass_logo():
    check_student_pass_logo("engeto", student_pass=True, logo_path="logos/engeto.svg")


def test_check_student_pass_logo_without_student_pass():
    check_student_pass_logo("engeto", student_pass=False, logo_path=None)


def test_check_student_pass_logo_missing():
    with pytest.raises(ValueError, match="engeto"):
        check_student_pass_logo("engeto", student_pass=True, logo_path=None)
