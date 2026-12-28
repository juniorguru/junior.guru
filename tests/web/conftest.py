"""
Harness for testing the behavior of interactive pages in a real browser

Each test fills an in-memory database with sample data, renders a single
Jinja page from src/jg/coop/web/docs with the real template filters and
macros, wraps it in a minimal HTML document with the real JS and CSS bundle,
and serves it to Playwright as if it was https://junior.guru/<path>.
"""

import subprocess
from collections.abc import Callable, Generator
from functools import cache
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from jinja2 import Environment, Template
from mkdocs.utils.meta import get_data as parse_document
from peewee import SqliteDatabase
from playwright.sync_api import (
    Browser,
    Error as PlaywrightError,
    Page,
    Route,
    expect,
    sync_playwright,
)

from jg.coop.lib import brand
from jg.coop.lib.browser import launch_browser
from jg.coop.models.jobs_listing import JobsListingPage
from jg.coop.web.context import get_candidates_context, get_jobs_context
from jg.coop.web.generators import build_listing_meta
from web.helpers import create_listing_pages

from testing_utils import create_template_env, prepare_test_db


WEB_DIR = Path("src/jg/coop/web")

DOCS_DIR = WEB_DIR / "docs"

BASE_URL = brand.SITE_URL.removesuffix("/")


# Pages are served from memory, so there's no need to wait long
expect.set_options(timeout=2_000)


@pytest.fixture
def test_db() -> Generator[SqliteDatabase]:
    yield from prepare_test_db()


@pytest.fixture(scope="session")
def static_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    static_dir = tmp_path_factory.mktemp("static")
    subprocess.run(["node", "esbuild.js", str(static_dir.absolute())], check=True)
    return static_dir


def render(
    template_path: str,
    context: dict[str, Any],
    url: str,
    page_meta: dict[str, Any] | None = None,
) -> str:
    source = (DOCS_DIR / template_path).read_text(encoding="utf-8-sig")
    content, meta = parse_document(source)
    return render_string(content, context, url, meta | (page_meta or {}))


def render_string(
    source: str,
    context: dict[str, Any],
    url: str,
    page_meta: dict[str, Any] | None = None,
) -> str:
    """
    Renders given Jinja source, e.g. a snippet calling a macro, as a page
    """
    page = SimpleNamespace(url=url.lstrip("/"), meta=page_meta or {})
    html = compile_template(source).render(page=page, pages=[], base_url="/", **context)
    return wrap_html(html)


@cache
def create_web_template_env() -> Environment:
    """
    Creates a Jinja environment for pages, cached, because compiling is slow
    """
    env = create_template_env()
    env.filters["docs_url"] = lambda files, src_path: docs_url_stub(src_path)
    return env


@cache
def compile_template(source: str) -> Template:
    """
    Compiles given Jinja source, cached, so that each page is compiled only once
    """
    return create_web_template_env().from_string(source)


def docs_url_stub(src_path: str) -> str:
    """
    Mimics how MkDocs turns a source path into a URL, e.g. jobs/brno.jinja to /jobs/brno/
    """
    path = Path(src_path).with_suffix("").as_posix()
    if path == "index" or path.endswith("/index"):
        path = path.removesuffix("index")
    return f"/{path.strip('/')}/".replace("//", "/")


def wrap_html(html: str) -> str:
    """
    Wraps given HTML in a minimal document with the real JS and CSS bundle
    """
    return (
        "<!DOCTYPE html>"
        '<html lang="cs"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<link rel="stylesheet" href="/static/css/index.css">'
        '<script defer src="/static/js/index.js"></script>'
        f"</head><body>{html}</body></html>"
    )


# Package scope, because the sync Playwright API keeps an event loop running,
# which would break any async tests executed while the browser is open. Session
# scope would keep the browser open for the whole run. Needs __init__.py here,
# otherwise the package scope is the whole session
@pytest.fixture(scope="package")
def browser() -> Generator[Browser]:
    with sync_playwright() as playwright:
        try:
            browser = launch_browser(playwright)
        except PlaywrightError as e:
            if "Executable doesn't exist" in str(e):
                e.add_note(
                    "Install the browser with 'uv run playwright install chromium', "
                    "or set JG_CHROMIUM_EXECUTABLE_PATH to a Chromium executable"
                )
            raise
        yield browser
        browser.close()


@pytest.fixture
def context_options() -> dict[str, Any]:
    """
    Options for the browser context, override to change them for a module or test
    """
    return {}


@pytest.fixture
def page(
    browser: Browser, static_dir: Path, context_options: dict[str, Any]
) -> Generator[Page]:
    context = browser.new_context(base_url=BASE_URL, **context_options)
    page = context.new_page()
    yield page
    context.close()


@pytest.fixture
def serve(page: Page, static_dir: Path) -> Callable[[str], None]:
    """
    Serves given HTML for any page URL, and the JS/CSS bundle for /static/

    Requests outside of junior.guru are blocked, so that clicking an external
    link never reaches the internet, even if it opens in a new tab.
    """

    def serve(html: str) -> None:
        def handle(route: Route) -> None:
            if not route.request.url.startswith(f"{BASE_URL}/"):
                route.abort()
                return
            path = route.request.url.removeprefix(BASE_URL).split("?")[0]
            if path.startswith("/static/"):
                file_path = static_dir / path.removeprefix("/static/")
                if file_path.is_file():
                    route.fulfill(path=file_path)
                else:
                    route.fulfill(status=404)
            else:
                route.fulfill(body=html, content_type="text/html; charset=utf-8")

        page.context.route("**/*", handle)

    return serve


@pytest.fixture
def jobs_page(test_db: SqliteDatabase, serve: Callable[[str], None]) -> Callable:
    """
    Renders jobs.jinja from whatever jobs are in the test database

    It also creates the listing pages, such as /jobs/brno/, /jobs/part-time/, or /jobs/python/,
    from the real YAML, and renders them as the real website does.
    """

    create_listing_pages()

    def jobs_page(url: str = "/jobs/") -> None:
        context = get_jobs_context()
        page_meta = None
        if url != "/jobs/":
            # Mimics the generator and on_docs_page_context of the real website
            listing = JobsListingPage.get_by_slug(url.strip("/").removeprefix("jobs/"))
            page_meta = build_listing_meta({}, listing)
            context["jobs_listing"] = listing
        serve(render("jobs.jinja", context, url, page_meta))

    return jobs_page


@pytest.fixture
def candidates_page(test_db: SqliteDatabase, serve: Callable[[str], None]) -> Callable:
    """
    Renders candidates.jinja from whatever candidates are in the test database
    """

    def candidates_page() -> None:
        serve(render("candidates.jinja", get_candidates_context(), "/candidates/"))

    return candidates_page
