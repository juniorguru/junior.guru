import re
from typing import Any

import pytest
from playwright.sync_api import Page, expect
from web.helpers import create_candidate


@pytest.fixture
def context_options() -> dict[str, Any]:
    return {"java_script_enabled": False}


def test_without_js_all_candidates_are_listed(page: Page, candidates_page):
    create_candidate(name="Ada Lovelace", skills=["Python"])
    create_candidate(name="Grace Hopper", skills=["COBOL"])
    candidates_page()
    page.goto("/candidates/")

    expect(page.locator(".catalog-item.tagged:visible")).to_have_count(2)
    expect(page.locator(".catalog-empty")).to_be_hidden()


def test_without_js_filters_show_error(page: Page, candidates_page):
    create_candidate(name="Ada Lovelace", skills=["Python"], languages=["English"])
    candidates_page()
    page.goto("/candidates/")

    expect(page.locator(".catalog-filters")).to_have_class(re.compile(r"\bnoscript\b"))
    expect(page.locator(".catalog-noscript")).to_have_count(3)
    expect(page.locator(".catalog-noscript").first).to_be_visible()
    # to_have_text() would treat the non-breaking space as a regular one
    assert "a\xa0filtrování" in page.locator(".catalog-noscript").first.text_content()
    expect(page.locator(".catalog-filters [data-tag='python']")).to_be_hidden()


def test_without_js_candidates_are_closed_links_to_github(page: Page, candidates_page):
    create_candidate(name="Ada Lovelace", github_username="ada", email="a@example.com")
    candidates_page()
    page.goto("/candidates/")

    item = page.locator(".catalog-item.tagged")
    expect(item.locator(".catalog-title-link")).to_be_visible()
    expect(item.locator(".catalog-title-link")).to_have_attribute(
        "href", "https://github.com/ada"
    )
    expect(item.locator(".catalog-actions")).to_be_hidden()
    expect(item.locator(".candidates-projects")).to_be_hidden()
    expect(item.locator(".candidates-action-email")).to_be_hidden()
