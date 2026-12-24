"""
Compares two builds of the site: computed styles of all elements, or screenshots

Temporary, for the migration from Bootstrap. Usage:

    uv run python scripts/compare_site.py styles before/ after/ --width 375 --width 1280
    uv run python scripts/compare_site.py screenshots before/ after/ --browser firefox
"""

import io
import json
import mimetypes
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
from pathlib import Path
from urllib.parse import unquote, urlparse

import click
from PIL import Image, ImageChops
from playwright.sync_api import Page, Route, sync_playwright


ORIGIN = "http://site.test"

STATES = {
    "hover": [":hover"],
    "focus": [":focus-visible", ":focus-within", ":focus"],
    "active": [":active"],
    "visited": [":visited"],
    "disabled": [":disabled"],
}

HIDE_CSS = """
canvas, audio, svg.rough-annotation { visibility: hidden !important }
"""

REDIRECT_RE = re.compile(r"http-equiv=.?refresh|window\.location", re.IGNORECASE)

INIT_JS = """
window.listProperties = () => {
  const names = new Set(["width", "height"]);
  const visit = (rules) => {
    for (const rule of rules) {
      for (const name of rule.style ?? []) if (!name.startsWith("--")) names.add(name);
      if (rule.cssRules) visit(rule.cssRules);
    }
  };
  for (const sheet of document.styleSheets) visit(sheet.cssRules);
  return [...names];
};
window.collectStyles = () => {
  const skip = "svg.rough-annotation, svg.rough-annotation *, script, style, head, head *";
  const result = [];
  for (const element of document.querySelectorAll("*")) {
    if (element.matches(skip)) continue;
    const name = element.tagName.toLowerCase() + [...element.classList].map((c) => "." + c).join("");
    for (const pseudo of [null, "::before", "::after", "::marker", "::placeholder"]) {
      const style = getComputedStyle(element, pseudo);
      if ((pseudo === "::before" || pseudo === "::after") && style.content === "none") {
        result.push([name + pseudo, ""]);
        continue;
      }
      if (pseudo === "::placeholder" && element.tagName !== "INPUT") continue;
      if (pseudo === "::marker" && style.display !== "list-item" && element.tagName !== "LI") continue;
      const text = window.comparedProperties.map((p) => p + ":" + style.getPropertyValue(p));
      result.push([name + (pseudo ?? ""), text.join("\\n")]);
    }
  }
  return result;
};
window.hashStyles = () => {
  document.getAnimations().forEach((animation) => animation.cancel());
  window.collected = window.collectStyles();
  return window.collected.map(([name, text]) => {
    let hash = 5381;
    for (let i = 0; i < text.length; i++) hash = (hash * 33 + text.charCodeAt(i)) | 0;
    return hash;
  });
};
"""


@click.group()
def main():
    pass


def common_options(command):
    for option in [
        click.argument("before", type=click.Path(exists=True, path_type=Path)),
        click.argument("after", type=click.Path(exists=True, path_type=Path)),
        click.option("--browser", default="chromium"),
        click.option("--width", "widths", type=int, multiple=True, default=[1280]),
        click.option("--page", "pattern", default=".", help="Regex to filter pages"),
        click.option("--sample", is_flag=True, help="Only a few pages of each type"),
        click.option("--workers", default=10),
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
    widths: tuple[int],
    pattern: str,
    sample: bool,
    workers: int,
    state: str,
    script: str,
    limit: int,
):
    pages = list_pages(before, after, pattern, sample)
    properties = list_properties([before, after], browser)
    job = partial(
        compare_styles, before, after, browser, widths, state, script, properties
    )
    counter, examples, broken = Counter(), {}, set()
    with ProcessPoolExecutor(workers) as executor:
        for differences in executor.map(job, chunk(pages, workers * 4)):
            for url, width, key in differences:
                counter[key] += 1
                examples.setdefault(key, f"{url} @{width}")
                broken.add(url)
    for key, count in counter.most_common(limit):
        click.echo(f"{count}x {key}   [{examples[key]}]")
    click.echo(
        f"{len(pages)} pages, widths {widths}, state {state}: "
        f"{len(broken)} pages differ, {len(counter)} kinds of differences"
    )


@main.command()
@common_options
@click.option("--output", type=click.Path(path_type=Path), required=True)
def screenshots(
    before: Path,
    after: Path,
    browser: str,
    widths: tuple[int],
    pattern: str,
    sample: bool,
    workers: int,
    output: Path,
):
    output.mkdir(parents=True, exist_ok=True)
    pages = list_pages(before, after, pattern, sample)
    job = partial(compare_screenshots, before, after, browser, widths, output)
    differing = 0
    with ProcessPoolExecutor(workers) as executor:
        for differences in executor.map(job, chunk(pages, workers * 4)):
            for line in differences:
                differing += 1
                click.echo(line)
    click.echo(f"{browser}: {len(pages)} pages, widths {widths}: {differing} differ")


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


def force_state(css: str, state: str) -> str:
    """Turns pseudo-classes to a class with the same specificity"""
    for pseudo in STATES.get(state, []):
        css = re.sub(re.escape(pseudo) + r"(?![\w-])", ".forced-state", css)
    return css


def serve(root: Path, state: str, route: Route):
    url = urlparse(route.request.url)
    path = root / unquote(url.path).lstrip("/")
    if path.is_dir():
        path = path / "index.html"
    if url.netloc != urlparse(ORIGIN).netloc or not path.is_file():
        return route.abort()
    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    if path.suffix == ".css":
        body = force_state(path.read_text(), state).encode()
    else:
        body = path.read_bytes()
    route.fulfill(body=body, content_type=content_type)


def open_page(browser, root: Path, state: str = "none") -> Page:
    context = browser.new_context(reduced_motion="reduce")
    page = context.new_page()
    page.route("**/*", partial(serve, root, state))
    page.clock.install()
    page.add_init_script(INIT_JS)
    return page


def load(page: Page, url: str, width: int, state: str = "none", script: str = ""):
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(f"{ORIGIN}/{url}", wait_until="load")
    page.add_style_tag(content=HIDE_CSS)
    if state != "none":
        page.evaluate(
            "document.querySelectorAll('body, body *')"
            ".forEach((e) => e.classList.add('forced-state'))"
        )
    if script:
        page.evaluate(script)
    page.evaluate(
        """async () => {
            document.querySelectorAll("img[loading=lazy]").forEach((i) => (i.loading = "eager"));
            await document.fonts.ready;
            await Promise.all([...document.images].map((i) => i.decode().catch(() => {})));
            document.querySelectorAll(".tooltip").forEach((e) => e.remove());
            document.getAnimations().forEach((animation) => animation.cancel());
        }"""
    )


def compare_styles(
    before: Path,
    after: Path,
    browser_name: str,
    widths: tuple[int],
    state: str,
    script: str,
    properties: list[str],
    urls: list[str],
) -> list[tuple[str, int, str]]:
    result = []
    with sync_playwright() as playwright:
        browser = getattr(playwright, browser_name).launch()
        pages = [open_page(browser, root, state) for root in (before, after)]
        for page in pages:
            page.add_init_script(
                f"window.comparedProperties = {json.dumps(properties)}"
            )
        for url in urls:
            for page in pages:
                load(page, url, widths[0], state, script)
            for width in widths:
                hashes = []
                for page in pages:
                    page.set_viewport_size({"width": width, "height": 900})
                    hashes.append(page.evaluate("hashStyles()"))
                if len(hashes[0]) != len(hashes[1]):
                    sizes = [len(h) for h in hashes]
                    result.append((url, width, f"DOM differs {sizes}"))
                    continue
                indexes = [i for i, (a, b) in enumerate(zip(*hashes)) if a != b]
                if not indexes:
                    continue
                details = [
                    page.evaluate("(ids) => ids.map((i) => collected[i])", indexes)
                    for page in pages
                ]
                for (_, text_before), (name, text_after) in zip(*details):
                    changes = diff_styles(text_before, text_after)
                    if len(changes) > 8:
                        changes = [*changes[:8], f"and {len(changes) - 8} more"]
                    if changes:
                        result.append(
                            (url, width, f"{name} {{ {'; '.join(changes)} }}")
                        )
        browser.close()
    return result


def list_properties(roots: list[Path], browser_name: str) -> list[str]:
    names = set()
    with sync_playwright() as playwright:
        browser = getattr(playwright, browser_name).launch()
        for root in roots:
            page = open_page(browser, root)
            page.goto(f"{ORIGIN}/index.html", wait_until="load")
            names.update(page.evaluate("listProperties()"))
        browser.close()
    return sorted(names)


# Consequences of other differences, they would only repeat what's already reported
DERIVED = re.compile(
    r"^(perspective-origin|transform-origin|(margin|border|padding)-inline.*"
    r"|backface-visibility|outline-(color|width)|clip|clip-path)$"
)


def diff_styles(before: str, after: str) -> list[str]:
    a, b = (
        dict(line.split(":", 1) for line in text.split("\n") if ":" in line)
        for text in (before, after)
    )
    return [
        f"{name}: {a.get(name, '')[:80]} -> {b.get(name, '')[:80]}"
        for name in sorted(a.keys() | b.keys())
        if a.get(name) != b.get(name) and not DERIVED.match(name)
    ]


def compare_screenshots(
    before: Path,
    after: Path,
    browser_name: str,
    widths: tuple[int],
    output: Path,
    urls: list[str],
) -> list[str]:
    result = []
    with sync_playwright() as playwright:
        browser = getattr(playwright, browser_name).launch()
        pages = [open_page(browser, root) for root in (before, after)]
        for url, width in product(urls, widths):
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


def save_difference(shots: list[list[Image.Image]], path: Path):
    for before, after in zip(*shots):
        if before.size != after.size or diff_slices([before], [after]):
            width = before.width + after.width
            image = Image.new("RGB", (width, max(before.height, after.height)))
            image.paste(before, (0, 0))
            image.paste(after, (before.width, 0))
            image.save(path)
            return


if __name__ == "__main__":
    main()
