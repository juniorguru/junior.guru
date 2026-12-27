"""
Compares two builds of the site: computed styles of all elements, or screenshots

A tool for refactoring CSS, to prove that a change doesn't change looks. Usage:

    uv run jg compare build .compare/after
    uv run jg compare check .compare/before .compare/after
    uv run jg compare styles before/ after/ --width 375 --width 1280
    uv run jg compare screenshots before/ after/ --browser firefox --output DIR
"""

import hashlib
import io
import json
import mimetypes
import multiprocessing
import os
import random
import re
import signal
import threading
import time
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from itertools import product
from pathlib import Path
from types import FrameType
from urllib.parse import unquote, urljoin, urlparse

import click
import peewee
from lxml import html as lxml_html
from PIL import Image, ImageChops
from playwright.sync_api import Browser, Page, Route, sync_playwright

from jg.coop.cli.web import main as web
from jg.coop.lib import loggers
from jg.coop.lib.browser import launch_browser


logger = loggers.from_path(__file__)

ORIGIN = "http://site.test"

BUILDS_DIR = Path(".compare")

# comparing keeps several cores busy for long, so it yields to the rest of the machine
NICE = 10

DEFAULT_WORKERS = 3

# a page which takes longer is stuck, and fails the command
PAGE_TIMEOUT = 300

# attributes which hold content or change between builds without changing looks
IGNORED_ATTRIBUTES = {
    "alt",
    "content",
    "height",
    "href",
    "id",
    "src",
    "srcset",
    "style",
    "title",
    "value",
    "width",
}

# attributes whose values stylesheets select, see base/reset.css
STYLED_ATTRIBUTES = {"role", "type"}

STATES = {
    "hover": [":hover"],
    "focus": [":focus-visible", ":focus-within", ":focus"],
    "active": [":active"],
    "visited": [":visited"],
    "disabled": [":disabled"],
    "target": [":target"],
}

# classes which JS adds and removes
JS_CLASSES = [
    "open",
    "active",
    "matching",
    "noscript",
    "is-preparing",
    "is-animating",
    "above",
]

CHECK_WIDTHS = [375, 600, 768, 992, 1280, 1400]


@dataclass(frozen=True)
class Measurement:
    label: str
    width: int = 1280
    forced: tuple[str, ...] = ()  # pseudo-classes and classes forced on all elements
    hidden_shown: bool = False
    motion: bool = False


def forced_pseudos(*states: str) -> tuple[str, ...]:
    return tuple(pseudo[1:] for state in states for pseudo in STATES[state])


CHECK_MEASUREMENTS = [
    *(
        Measurement(f"{width}{' shown' if shown else ''}", width, hidden_shown=shown)
        for shown in (False, True)
        for width in CHECK_WIDTHS
    ),
    *(Measurement(state, forced=forced_pseudos(state)) for state in STATES),
    Measurement("visited hover", forced=forced_pseudos("visited", "hover")),
    Measurement("focus, not visible", forced=("focus", "focus-within")),
    *(Measurement(f".{name}", forced=(f"class-{name}",)) for name in JS_CLASSES),
    Measurement(".active hover", forced=("class-active", *forced_pseudos("hover"))),
    Measurement("motion", motion=True),
]

HIDE_CSS = """
canvas, audio, svg.rough-annotation { visibility: hidden !important }
"""

BROWSERS = ["chromium", "firefox", "webkit"]

REDIRECT_RE = re.compile(r"http-equiv=.?refresh|window\.location", re.IGNORECASE)

# added to the compared pages, holds what runs in the browser
INIT_JS = Path(__file__).with_name("compare.js").read_text()


@click.group()
def main() -> None:
    os.nice(NICE)


@main.command()
@click.argument("output", type=click.Path(path_type=Path))
def build(output: Path) -> None:
    """Builds the site with seeded randomness, replacing OUTPUT"""
    if not output.resolve().is_relative_to(BUILDS_DIR.resolve()):
        raise click.BadParameter(f"must be under {BUILDS_DIR}/", param_hint="OUTPUT")
    seed_randomness()
    web(["build", str(output)])


def seed_randomness() -> None:
    random.seed(0)
    # random order of candidates comes from SQLite, which can't be seeded
    _getattr = type(peewee.fn).__getattr__

    def getattr_(self: object, name: str) -> Callable:
        return (
            (lambda: peewee.SQL("1"))
            if name.lower() == "random"
            else _getattr(self, name)
        )

    type(peewee.fn).__getattr__ = getattr_


@main.command()
@click.argument("before", type=click.Path(exists=True, path_type=Path))
@click.argument("after", type=click.Path(exists=True, path_type=Path))
@click.option("--page", "pattern", default=".", help="Regex to filter pages")
@click.option(
    "--all",
    "all_pages",
    is_flag=True,
    help="Compare every page, not only representatives",
)
@click.option("--workers", default=DEFAULT_WORKERS)
@click.option("--limit", default=40)
def check(
    before: Path,
    after: Path,
    pattern: str,
    all_pages: bool,
    workers: int,
    limit: int,
) -> None:
    """Compares styles of pages at several widths and in all states"""
    pages = list_pages(before, after, pattern, sample=False)
    if not all_pages and pattern == ".":
        pages = representative_pages(before, after, pages)
    logger.info(f"Comparing {len(pages)} pages in all states and widths")
    # the biggest first and spread across chunks, to keep all workers busy
    pages.sort(key=lambda page: (before / page).stat().st_size, reverse=True)
    properties, state_properties = list_properties([before, after], "chromium")
    job = partial(check_pages, before, after, properties, state_properties)
    differences = diff_at_rules(
        *(list_at_rules(root, "chromium") for root in (before, after))
    )
    with worker_pool(workers) as executor:
        for result in executor.map(job, chunk(pages, workers * 8)):
            differences.extend(result)
    broken = echo_summary(differences, limit)
    for url in sorted(broken)[:limit]:
        click.echo(f"differs: {url}")
    click.echo(f"checked {len(pages)} pages")
    click.echo(f"{len(broken)} pages differ")
    if broken:
        raise SystemExit(1)


def echo_summary(differences: list[tuple[str, str, str]], limit: int) -> set[str]:
    """Prints the summary of differences and returns pages which differ"""
    lines, broken = summarize_differences(differences, limit)
    for line in lines:
        click.echo(line)
    return broken


def summarize_differences(
    differences: list[tuple[str, str, str]], limit: int
) -> tuple[list[str], set[str]]:
    """Returns lines about the most common differences and pages which differ"""
    counter, examples, broken = Counter(), {}, set()
    for url, where, key in differences:
        counter[key] += 1
        examples.setdefault(key, f"{url} @{where}")
        broken.add(url)
    lines = [
        f"{count}x {key}   [{examples[key]}]"
        for key, count in counter.most_common(limit)
    ]
    if len(counter) > limit:
        lines.append(f"and {len(counter) - limit} more kinds of differences")
    return lines, broken


def common_options(command: Callable) -> Callable:
    for option in [
        click.argument("before", type=click.Path(exists=True, path_type=Path)),
        click.argument("after", type=click.Path(exists=True, path_type=Path)),
        click.option("--browser", type=click.Choice(BROWSERS), default="chromium"),
        click.option("--width", "widths", type=int, multiple=True, default=[1280]),
        click.option("--page", "pattern", default=".", help="Regex to filter pages"),
        click.option("--sample", is_flag=True, help="Only a few pages of each type"),
        click.option("--workers", default=DEFAULT_WORKERS),
    ][::-1]:
        command = option(command)
    return command


@main.command()
@common_options
@click.option("--state", type=click.Choice(["none", *STATES]), default="none")
@click.option("--script", default="", help="JS to run on the page before comparing")
@click.option("--limit", default=40)
def styles(
    before: Path,
    after: Path,
    browser: str,
    widths: tuple[int, ...],
    pattern: str,
    sample: bool,
    workers: int,
    state: str,
    script: str,
    limit: int,
) -> None:
    """Compares styles of pages at given widths, optionally in a state"""
    pages = list_pages(before, after, pattern, sample)
    properties, _ = list_properties([before, after], browser)
    job = partial(
        compare_styles, before, after, browser, widths, state, script, properties
    )
    differences = []
    with worker_pool(workers) as executor:
        for result in executor.map(job, chunk(pages, workers * 4)):
            differences.extend(result)
    broken = echo_summary(differences, limit)
    click.echo(
        f"{len(pages)} pages, widths {widths}, state {state}: "
        f"{len(broken)} pages differ"
    )
    if broken:
        raise SystemExit(1)


@main.command()
@common_options
@click.option("--output", type=click.Path(path_type=Path), required=True)
def screenshots(
    before: Path,
    after: Path,
    browser: str,
    widths: tuple[int, ...],
    pattern: str,
    sample: bool,
    workers: int,
    output: Path,
) -> None:
    """Compares screenshots of pages at given widths, saving those which differ to OUTPUT"""
    output.mkdir(parents=True, exist_ok=True)
    pages = list_pages(before, after, pattern, sample)
    job = partial(compare_screenshots, before, after, browser, widths, output)
    differing = 0
    with worker_pool(workers) as executor:
        for differences in executor.map(job, chunk(pages, workers * 4)):
            for line in differences:
                differing += 1
                click.echo(line)
    click.echo(f"{browser}: {len(pages)} pages, widths {widths}: {differing} differ")
    if differing:
        raise SystemExit(1)


def list_pages(before: Path, after: Path, pattern: str, sample: bool) -> list[str]:
    before_pages, after_pages = (
        {str(path.relative_to(root)) for path in root.rglob("*.html")}
        for root in (before, after)
    )
    if before_pages != after_pages:
        raise click.ClickException(f"Pages differ: {before_pages ^ after_pages}")
    pages = sorted(
        page
        for page in before_pages
        if re.search(pattern, page)
        and not REDIRECT_RE.search((before / page).read_text())
    )
    if not pages:
        raise click.ClickException(f"No pages to compare match {pattern!r}")
    return sample_pages(pages) if sample else pages


def sample_pages(pages: list[str], per_type: int = 3) -> list[str]:
    """Picks all top-level pages and a few from each directory with many of them"""
    counts: Counter[str] = Counter()
    result = []
    for page in pages:
        parts = Path(page).parts
        if len(parts) > 2:
            counts[parts[0]] += 1
            if counts[parts[0]] > per_type:
                continue
        result.append(page)
    return result


def chunk(items: list, count: int) -> list[list]:
    return [part for i in range(count) if (part := items[i::count])]


@contextmanager
def worker_pool(workers: int) -> Iterator[ProcessPoolExecutor]:
    """Terminates the workers, and so their browsers, when the comparison is interrupted"""
    executor = ProcessPoolExecutor(workers, initializer=remember_parent)
    try:
        yield executor
    except BaseException:
        for process in multiprocessing.active_children():
            process.terminate()
        raise
    finally:
        executor.shutdown(wait=True)


PARENT_PID: int | None = None


def remember_parent() -> None:
    """Starts a worker which exits as soon as the comparison is gone, and so its browsers with it"""
    global PARENT_PID
    PARENT_PID = os.getppid()
    threading.Thread(target=exit_when_orphaned, daemon=True).start()


def exit_when_orphaned() -> None:
    while os.getppid() == PARENT_PID:
        time.sleep(1)
    os._exit(1)


def start_page(url: str) -> None:
    """Fails if the page takes too long, instead of hanging"""

    def expire(signum: int, frame: FrameType | None) -> None:
        raise TimeoutError(f"{url} didn't finish in {PAGE_TIMEOUT} seconds")

    signal.signal(signal.SIGALRM, expire)
    signal.alarm(PAGE_TIMEOUT)


def stop_timer() -> None:
    signal.alarm(0)


def page_features(content: str) -> frozenset[str]:
    """
    Tags, classes, attributes, inline styles and styled values of elements, and
    which element is in which, without text and repetition
    """
    features: set[str] = set()

    def visit(element: lxml_html.HtmlElement, parent: str) -> None:
        classes = sorted(element.get("class", "").split())
        name = element.tag + "".join(f".{cls}" for cls in classes)
        features.add(name)
        if parent:
            features.add(f"{parent} > {name}")
        for attribute in element.attrib:
            if attribute != "class" and attribute not in IGNORED_ATTRIBUTES:
                features.add(f"{name}[{attribute}]")
            if attribute in STYLED_ATTRIBUTES:
                features.add(f"{name}[{attribute}={element.get(attribute)}]")
        if style := element.get("style"):
            features.add(f"{name}[style={style}]")
        for child in element:
            if isinstance(child.tag, str):
                visit(child, name)

    visit(lxml_html.fromstring(content), "")
    return frozenset(features)


def choose_pages(features: dict[str, frozenset[str]]) -> list[str]:
    """Greedily picks pages until each feature is in at least one of them"""
    remaining = dict(features)
    uncovered = set().union(*features.values())
    chosen = []
    while uncovered:
        page = max(sorted(remaining), key=lambda p: len(remaining[p] & uncovered))
        chosen.append(page)
        uncovered -= remaining.pop(page)
    return sorted(chosen)


def tag_features(before: frozenset[str], after: frozenset[str]) -> frozenset[str]:
    """Features of a page in both builds, which don't mix"""
    return frozenset(
        [f"before {feature}" for feature in before]
        + [f"after {feature}" for feature in after]
    )


def representative_pages(before: Path, after: Path, pages: list[str]) -> list[str]:
    features = {
        page: tag_features(
            *(page_features((root / page).read_text()) for root in (before, after))
        )
        for page in pages
    }
    chosen = choose_pages(features)
    logger.info(f"Picked {len(chosen)} of {len(pages)} pages covering all structures")
    return chosen


def force_states(css: str, states: Sequence[str], classes: Sequence[str] = ()) -> str:
    """Turns pseudo-classes and classes to classes with the same specificity"""
    for name in classes:
        css = re.sub(rf"\.{re.escape(name)}(?![\w-])", f".forced-class-{name}", css)
    for state in states:
        for pseudo in STATES[state]:
            css = re.sub(re.escape(pseudo) + r"(?![\w-])", f".forced-{pseudo[1:]}", css)
    return css


def serve(
    root: Path, states: Sequence[str], classes: Sequence[str], route: Route
) -> None:
    url = urlparse(route.request.url)
    path = root / unquote(url.path).lstrip("/")
    if path.is_dir():
        path = path / "index.html"
    if url.netloc != urlparse(ORIGIN).netloc or not path.is_file():
        return route.abort()
    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    if path.suffix == ".css":
        body = force_states(path.read_text(), states, classes).encode()
    else:
        body = path.read_bytes()
    route.fulfill(body=body, content_type=content_type)


def open_page(
    browser: Browser,
    root: Path,
    states: Sequence[str] = (),
    classes: Sequence[str] = (),
) -> Page:
    context = browser.new_context(reduced_motion="reduce")
    page = context.new_page()
    page.route("**/*", partial(serve, root, states, classes))
    page.clock.install()
    page.add_init_script(INIT_JS)
    return page


def load(page: Page, url: str, width: int, script: str = "") -> None:
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(f"{ORIGIN}/{url}", wait_until="load")
    page.add_style_tag(content=HIDE_CSS)
    if script:
        page.evaluate(script)
    page.evaluate(
        """async () => {
            document.querySelectorAll("img[loading=lazy]").forEach((i) => (i.loading = "eager"));
            await document.fonts.ready;
            await Promise.all([...document.images].map((i) => i.decode().catch(() => {})));
            document.getAnimations().forEach((animation) => animation.cancel());
        }"""
    )


def compare_styles(
    before: Path,
    after: Path,
    browser_name: str,
    widths: tuple[int, ...],
    state: str,
    script: str,
    properties: list[str],
    urls: list[str],
) -> list[tuple[str, str, str]]:
    result = []
    with sync_playwright() as playwright:
        browser = launch_browser(playwright, browser_name)
        states = [state] if state != "none" else []
        pages = open_pages(browser, (before, after), states)
        for url in urls:
            start_page(url)
            for page in pages:
                load(page, url, widths[0], script)
                if states:
                    page.evaluate(
                        "(names) => toggleState(names, true)", forced_pseudos(state)
                    )
            for width in widths:
                result.extend(
                    (url, str(width), key)
                    for key in compare_pages(pages, width, properties)
                )
        stop_timer()
        browser.close()
    return result


def open_pages(
    browser: Browser,
    roots: tuple[Path, Path],
    states: list[str],
    classes: Sequence[str] = (),
) -> list[Page]:
    pages = [open_page(browser, root, states, classes) for root in roots]
    for page in pages:
        page.add_init_script(f"window.jsClasses = {json.dumps(list(classes))}")
    return pages


def compare_pages(pages: list[Page], width: int, properties: list[str]) -> list[str]:
    inline = [page.evaluate("listInlineProperties()") for page in pages]
    properties = sorted(set(properties).union(*inline))
    hashes = []
    for page in pages:
        page.set_viewport_size({"width": width, "height": 900})
        hashes.append(page.evaluate("(p) => hashStyles(p)", properties))
    if len(hashes[0]) != len(hashes[1]):
        return [f"DOM differs {[len(h) for h in hashes]}"]
    indexes = [i for i, (a, b) in enumerate(zip(*hashes)) if a != b]
    if not indexes:
        return []
    details = [
        page.evaluate("([i, p]) => describeStyles(i, p)", [indexes, properties])
        for page in pages
    ]
    result = []
    for (name_before, text_before), (name, text_after) in zip(*details):
        changes = diff_styles(text_before, text_after)
        if len(changes) > 8:
            changes = [*changes[:8], f"and {len(changes) - 8} more"]
        if changes:
            result.append(f"{name} {{ {'; '.join(changes)} }}")
        elif name_before.split(".")[0] != name.split(".")[0]:
            result.append(f"DOM differs {name_before} -> {name}")
    return result


def check_pages(
    before: Path,
    after: Path,
    properties: list[str],
    state_properties: list[str],
    urls: list[str],
) -> list[tuple[str, str, str]]:
    result = []
    with sync_playwright() as playwright:
        browser = launch_browser(playwright)
        pages = open_pages(browser, (before, after), list(STATES), JS_CLASSES)
        for url in urls:
            start_page(url)
            measurements = CHECK_MEASUREMENTS
            for _ in range(4):  # a differing page is compared again before reporting
                differences = check_page(
                    pages, url, measurements, properties, state_properties
                )
                # only what differed is worth measuring again
                measurements = list(dict.fromkeys(m for m, _ in differences))
                if not differences:
                    break
            result.extend((url, m.label, key) for m, key in differences)
        stop_timer()
        browser.close()
    return result


def check_page(
    pages: list[Page],
    url: str,
    measurements: list[Measurement],
    properties: list[str],
    state_properties: list[str],
) -> list[tuple[Measurement, str]]:
    for page in pages:
        load(page, url, CHECK_WIDTHS[0])
        page.evaluate("toggleState([], false)")
    has_hidden = any(
        page.evaluate("!!document.querySelector('[hidden]')") for page in pages
    )
    result = []
    for measurement in measurements:
        if measurement.hidden_shown and not has_hidden:
            continue
        for page in pages:
            prepare(page, measurement, True)
        compared = state_properties if measurement.forced else properties
        result.extend(
            (measurement, key)
            for key in compare_pages(pages, measurement.width, compared)
        )
        for page in pages:
            prepare(page, measurement, False)
    return result


def prepare(page: Page, measurement: Measurement, on: bool) -> None:
    if measurement.forced:
        page.evaluate(
            "([names, on]) => toggleState(names, on)", [list(measurement.forced), on]
        )
    if measurement.hidden_shown:
        page.evaluate("(on) => toggleHidden(on)", on)
    if measurement.motion:
        page.emulate_media(reduced_motion="no-preference" if on else "reduce")


def list_at_rules(root: Path, browser_name: str) -> Counter[str]:
    with sync_playwright() as playwright:
        browser = launch_browser(playwright, browser_name)
        page = open_page(browser, root)
        page.goto(f"{ORIGIN}/index.html", wait_until="load")
        rules = page.evaluate("listAtRules()")
        browser.close()
    return Counter(hash_urls(css, href, root) for href, css in rules)


def hash_urls(css: str, base_url: str, root: Path) -> str:
    """Replaces URLs of files with hashes of their contents, so that moves don't count"""

    def replace(match: re.Match[str]) -> str:
        url = match.group(1)
        if url.startswith("data:"):
            return match.group(0)
        path = root / unquote(urlparse(urljoin(base_url, url)).path).lstrip("/")
        return f'url("{hashlib.md5(path.read_bytes()).hexdigest()}")'

    return re.sub(r'url\("([^"]*)"\)', replace, css)


def diff_at_rules(
    before: Counter[str], after: Counter[str]
) -> list[tuple[str, str, str]]:
    return [
        ("stylesheets", "rules", f"{sign} {css[:200]}")
        for sign, rules in (("-", before - after), ("+", after - before))
        for css in rules.elements()
    ]


def list_properties(
    roots: list[Path], browser_name: str
) -> tuple[list[str], list[str]]:
    """Returns all compared properties and those which can differ between states"""
    names, state_names = set(), set()
    with sync_playwright() as playwright:
        browser = launch_browser(playwright, browser_name)
        for root in roots:
            page = open_page(browser, root, list(STATES), JS_CLASSES)
            page.goto(f"{ORIGIN}/index.html", wait_until="load")
            all_found, state_found = page.evaluate("listProperties()")
            names.update(all_found)
            state_names.update(state_found)
        browser.close()
    return sorted(names), sorted(state_names)


# Usually consequences of other differences, listed only if there are no others
DERIVED = re.compile(
    r"^(perspective-origin|transform-origin|(margin|border|padding)-inline.*"
    r"|backface-visibility|outline-(color|width)|clip|clip-path)$"
)


def diff_styles(before: str, after: str) -> list[str]:
    a, b = (
        dict(line.split(":", 1) for line in text.split("\n") if ":" in line)
        for text in (before, after)
    )
    names = [n for n in sorted(a.keys() | b.keys()) if a.get(n) != b.get(n)]
    names = [n for n in names if not DERIVED.match(n)] or names
    return [f"{n}: {a.get(n, '')[:80]} -> {b.get(n, '')[:80]}" for n in names]


def compare_screenshots(
    before: Path,
    after: Path,
    browser_name: str,
    widths: tuple[int, ...],
    output: Path,
    urls: list[str],
) -> list[str]:
    result = []
    with sync_playwright() as playwright:
        browser = launch_browser(playwright, browser_name)
        pages = [open_page(browser, root) for root in (before, after)]
        for url, width in product(urls, widths):
            start_page(url)
            for _ in range(3):  # a differing page is shot again before it's reported
                shots = []
                for page in pages:
                    load(page, url, width)
                    shots.append(take_slices(page, width))
                if not (message := diff_slices(*shots)):
                    break
            else:
                name = url.replace("/", "_").removesuffix(".html")
                save_difference(shots, output / f"{name}-{browser_name}-{width}.png")
                result.append(f"{url} @{width}: {message}")
        stop_timer()
        browser.close()
    return result


def take_slices(page: Page, width: int, slice_height: int = 8000) -> list[Image.Image]:
    height = page.evaluate("document.documentElement.scrollHeight")
    slices = []
    for y in range(0, height, slice_height):
        clip = {
            "x": 0,
            "y": y,
            "width": width,
            "height": min(slice_height, height - y),
        }
        shot = page.screenshot(full_page=True, clip=clip, animations="disabled")
        slices.append(Image.open(io.BytesIO(shot)).convert("RGB"))
    return slices


def diff_slices(before: list[Image.Image], after: list[Image.Image]) -> str | None:
    if [image.size for image in before] != [image.size for image in after]:
        return f"size {[i.size for i in before]} -> {[i.size for i in after]}"
    for number, (a, b) in enumerate(zip(before, after)):
        difference = ImageChops.difference(a, b).point(lambda x: 255 if x > 2 else 0)
        if box := difference.getbbox():
            return f"slice {number} differs in {box}"
    return None


def save_difference(shots: list[list[Image.Image]], path: Path) -> None:
    for before, after in zip(*shots):
        if before.size != after.size or diff_slices([before], [after]):
            width = before.width + after.width
            image = Image.new("RGB", (width, max(before.height, after.height)))
            image.paste(before, (0, 0))
            image.paste(after, (before.width, 0))
            image.save(path)
            return
