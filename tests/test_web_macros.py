import re
from datetime import date
from enum import StrEnum, auto
from types import SimpleNamespace
from typing import Any

import pytest

from jg.coop.models.filter import BrowseAllLink, Filter, FilterTag

from testing_utils import create_template_env


class KindType(StrEnum):
    COLOR = auto()


def render_jobs_inline(call: str) -> str:
    """
    Renders given macro call as if it was on the /handbook/candidate/ page
    """
    job = SimpleNamespace(
        title="Junior Tester",
        company_name="Mergado",
        company_logo_path=None,
        is_submitted=False,
    )
    return render_macro(
        "jobs_inline",
        call,
        jobs=[job, job],
        page=SimpleNamespace(url="handbook/candidate/"),
        pages=[SimpleNamespace(src_path="jobs.jinja", url="jobs/")],
        base_url="../..",
    )


@pytest.mark.parametrize(
    "call, expected",
    [
        ("jobs_inline(jobs, 1)", "../../jobs/"),
        ("jobs_inline(jobs, 1, jobs_url='../../jobs/brno/')", "../../jobs/brno/"),
    ],
)
def test_jobs_inline_links_to_jobs_url(call: str, expected: str):
    html = render_jobs_inline(call)

    # One link for the job, one for the button in the footer
    assert re.findall(r'href="([^"]*)"', html) == [expected, expected]


def render_macro(name: str, call: str, **context: Any) -> str:
    """
    Renders given macro call as if it was on the /club/ page, unless the context
    says otherwise
    """
    template = create_template_env().from_string(
        "{% from 'macros.html' import " + name + " with context %}{{ " + call + " }}"
    )
    defaults = {
        "page": SimpleNamespace(url="club/"),
        "pages": [SimpleNamespace(src_path="club.md", url="club/")],
        "base_url": "..",
        "today": date(2026, 12, 25),
    }
    return template.render(defaults | context)


@pytest.mark.parametrize(
    "call, box_classes",
    [
        ("github_profile_form('homepage')", {"box", "box-bordered", "box-yellow"}),
        ("github_profile_form('jobs')", {"box", "box-bordered", "box-yellow"}),
        ("github_profile_form('jobs', boxed=False)", set()),
    ],
)
def test_github_profile_form_is_a_box_unless_said_otherwise(
    call: str, box_classes: set[str]
):
    html = render_macro("github_profile_form", call)
    classes = parse_classes(html, "fieldset")

    assert (
        "github-profile" in classes
        and classes
        & {
            "box",
            "box-bordered",
            "box-yellow",
        }
        == box_classes
    )


def test_jobs_form_box_is_not_a_box_within_a_box():
    html = render_macro("jobs_form_box", "jobs_form_box()", jobs_form_position=2)

    assert parse_classes(html, "fieldset") == {"github-profile", "jobs"}


@pytest.mark.parametrize(
    "placement, is_hidden",
    [
        ("homepage", False),
        ("handbook", False),
        ("jobs", True),
    ],
)
def test_github_profile_form_hides_the_label_only_on_jobs(
    placement: str, is_hidden: bool
):
    html = render_macro("github_profile_form", f"github_profile_form('{placement}')")

    assert ("visually-hidden" in parse_classes(html, "label")) is is_hidden


@pytest.mark.parametrize(
    "call, is_box",
    [
        ("club_testimonials()", True),
        ("club_testimonials(people=True)", False),
    ],
)
def test_club_testimonials_are_a_box_unless_with_people(call: str, is_box: bool):
    html = render_macro("club_testimonials", call)

    assert ("box" in parse_classes(html, "div")) is is_box


@pytest.mark.parametrize(
    "call, is_box",
    [
        ("club_teaser('Go')", True),
        ("club_teaser('Go', boxed=False)", False),
    ],
)
def test_club_teaser_is_a_box_unless_said_otherwise(call: str, is_box: bool):
    html = render_macro("club_teaser", call, members=[], members_total_count=0)

    assert ("box" in parse_classes(html, "div")) is is_box


@pytest.mark.parametrize(
    "call, href, rel, target",
    [
        (
            "catalog_title('Tester', 'https://example.com/')",
            "https://example.com/",
            "nofollow noopener",
            "_blank",
        ),
        (
            "catalog_title('Tester', '../jobs/123/', is_external=false)",
            "../jobs/123/",
            None,
            None,
        ),
    ],
)
def test_catalog_title_link(call: str, href: str, rel: str | None, target: str | None):
    html = render_macro("catalog_title", call)
    attributes = parse_attributes(html, "a")

    names = ("href", "rel", "target", "data-openable-visible")

    assert [attributes.get(name) for name in names] == [href, rel, target, "closed"]


def test_catalog_title_close_button_has_a_name():
    html = render_macro("catalog_title", "catalog_title('Tester', 'jobs/123/')")
    button = re.search(r"<button\b.*?</button>", html, re.DOTALL).group(0)

    assert parse_attributes(button, "i")["aria-label"] == "Zavřít"


def test_catalog_details_shows_the_body_under_the_heading_once_open():
    template = create_template_env().from_string(
        "{% from 'macros.html' import catalog_details %}"
        "{% call catalog_details('Škola') %}<ul></ul>{% endcall %}"
    )
    html = template.render()

    attributes = parse_attributes(html, "div")

    assert (
        "catalog-details" in parse_classes(html, "div")
        and attributes["data-openable-visible"] == "open"
        and "hidden" in attributes
        and "catalog-details-heading" in parse_classes(html, "h4")
        and re.search(r"Škola\s*</h4>\s*<ul></ul>\s*</div>", html)
    )


def test_catalog_filters_form_links_to_the_filter_browse_all_page():
    browsable = Filter(
        type=KindType.COLOR,
        heading="Barva",
        icon="palette",
        tags=[],
        browse_all=BrowseAllLink(text="Všechny barvy", doc_path="colors.jinja"),
    )
    html = render_macro(
        "catalog_filters_form",
        "catalog_filters_form(filters)",
        filters={"color": browsable},
        page=SimpleNamespace(url="colors/red/"),
        pages=[SimpleNamespace(src_path="colors.jinja", url="colors/")],
        base_url="../..",
    )

    links = re.findall(
        r"(<a [^>]*>)(?:(?!</a>).)*?"
        r'<span class="catalog-tag-link-label">\s*(.*?)\s*</span>',
        html,
        re.DOTALL,
    )
    links = [(parse_attributes(link, "a")["href"], label) for link, label in links]

    assert links == [("../", "Všechny barvy")]


@pytest.mark.parametrize(
    "is_fixed, state_classes, disabled, hidden, pressed",
    [
        (True, {"active", "disabled"}, True, False, "true"),
        (False, set(), False, True, "false"),
    ],
)
def test_catalog_filter_tag_is_pressed_for_good_if_fixed(
    is_fixed: bool,
    state_classes: set[str],
    disabled: bool,
    hidden: bool,
    pressed: str,
):
    tag = FilterTag(slug="red", type=KindType.COLOR, is_fixed=is_fixed)
    html = render_macro("catalog_filter_tag", "catalog_filter_tag(tag)", tag=tag)
    attributes = parse_attributes(html, "button")

    classes = parse_classes(html, "button")

    assert (
        {"badge", "catalog-tag"} <= classes
        and classes & {"active", "disabled"} == state_classes
        and ("disabled" in attributes) is disabled
        and ("hidden" in attributes) is hidden
        and attributes["aria-pressed"] == pressed
    )


def test_jobs_club_box_keeps_short_words_on_the_same_line():
    html = render_macro(
        "jobs_club_box",
        "jobs_club_box()",
        jobs_club_position=4,
        members=[],
        members_total_count=0,
    )
    paragraphs = re.findall(r'<p class="jobs-club-\w+">(.*?)</p>', html, re.DOTALL)
    text = " ".join(paragraphs + re.findall(r"Nakoukni\s+do\s+klubu", html))

    # a plain space after a word of one or two letters lets the line break there
    assert len(paragraphs) == 2 and not re.findall(r"\b\w{1,2}[ \n]", text)


def test_club_interests_section_items_are_bordered_boxes():
    topic = SimpleNamespace(name="Python", icon="code", is_hot=True)
    role = SimpleNamespace(icon_path="interests/python.svg", interest_name="Python")
    html = render_macro(
        "club_interests_section",
        "club_interests_section()",
        topic_discussions=[topic],
        interests=[(role, 10)],
    )
    items = re.findall(r'<li class="([^"]*interests-item[^"]*)">', html)

    assert len(items) == 2 and all(
        {"box", "box-bordered"} <= set(classes.split()) for classes in items
    )


def test_manual_job_card_shows_the_club_in_a_catalog_panel():
    job = SimpleNamespace(
        title="Junior Tester",
        url="https://example.com/",
        author=SimpleNamespace(initials="A. B."),
        upvotes_count=0,
        comments_count=0,
    )
    template = create_template_env().from_string(
        "{% from 'macros.html' import manual_job_card with context %}"
        "{{ manual_job_card(job, 2) }}"
    )
    html = template.render(
        job=job, page=SimpleNamespace(url="jobs/"), base_url="..", members=[]
    )

    assert re.search(r'<div class="catalog-panel jobs-club"', html)


@pytest.mark.parametrize(
    "is_submitted, link",
    [
        (True, ("/jobs/123/", None, None)),
        (False, ("https://junior.guru/jobs/123/", "nofollow noopener", "_blank")),
    ],
)
def test_job_card_links_are_internal_if_submitted(
    is_submitted: bool, link: tuple[str, str | None, str | None]
):
    job = SimpleNamespace(
        title="Junior Tester",
        url="https://junior.guru/jobs/123/",
        is_submitted=is_submitted,
        is_highlighted=False,
        company_logo_path="logos-jobs/unknown.webp",
        company_name="Mergado",
        location_text=None,
        tags=[],
        discord_url=None,
        company_url=None,
        company_linkedin_url="https://example.com/linkedin",
        company_atmoskop_url="https://example.com/atmoskop",
        company_jakybylpohovor_url="https://example.com/jakybylpohovor",
        company_search_url="https://example.com/search",
    )
    html = render_macro("job_card", "job_card(job)", job=job, base_url="..")
    links = [
        parse_attributes(tag, "a")
        for tag in re.findall(r"<a\b[^>]*>", html)
        if "catalog-title-link" in tag or "continue" in tag
    ]

    assert [
        tuple(attributes.get(name) for name in ("href", "rel", "target"))
        for attributes in links
    ] == [link, link]


def parse_classes(html: str, tag: str) -> set[str]:
    """
    Classes of the first such tag in the HTML
    """
    return set(parse_attributes(html, tag)["class"].split())


def parse_attributes(html: str, tag: str) -> dict[str, str]:
    """
    Attributes of the first such tag in the HTML, boolean ones with empty value
    """
    attributes = re.search(rf"<{tag}\b([^>]*)>", html).group(1)
    return dict(re.findall(r'([\w-]+)(?:="([^"]*)")?', attributes))
