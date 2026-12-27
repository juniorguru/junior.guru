import hashlib
import re
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import click
import peewee
import pytest
from click.testing import CliRunner
from PIL import Image
from playwright.sync_api import Error as PlaywrightError

from jg.coop.cli import compare
from jg.coop.cli.compare import (
    Measurement,
    check_pages,
    choose_pages,
    chunk,
    compare_screenshots,
    compare_styles,
    diff_at_rules,
    diff_slices,
    diff_styles,
    force_states,
    hash_urls,
    list_pages,
    list_properties,
    page_features,
    representative_pages,
    sample_pages,
    seed_randomness,
    summarize_differences,
)


JS_PATH = Path(compare.__file__).parent.parent / "js"


def test_js_classes_list_every_class_which_scripts_toggle():
    calls = [
        call
        for path in JS_PATH.glob("**/*.js")
        for call in re.findall(
            r"classList\s*\.\s*(?:add|toggle|remove)\(([^)]*)\)", path.read_text()
        )
    ]
    classes = {name for call in calls for name in re.findall(r'"([\w-]+)"', call)}

    # nothing styles the clones
    assert classes and classes - {"is-clone"} <= set(compare.JS_CLASSES)


def test_seed_randomness_fixes_order_given_by_the_database(monkeypatch):
    functions = type(peewee.fn)
    monkeypatch.setattr(functions, "__getattr__", functions.__getattr__)
    seed_randomness()

    assert peewee.fn.RANDOM().sql == "1"
    assert isinstance(peewee.fn.count(), peewee.Function)


def test_force_states_turns_pseudo_classes_to_classes():
    assert force_states(".btn:hover, .btn:focus-visible {}", ["hover"]) == (
        ".btn.forced-hover, .btn:focus-visible {}"
    )


def test_force_states_turns_classes_to_forced_classes():
    assert force_states(".open .open-item {}", [], ["open"]) == (
        ".forced-class-open .open-item {}"
    )


def test_sample_pages_picks_top_level_and_few_from_each_directory():
    pages = ["index.html", "a/1/index.html", "a/2/index.html"]
    assert sample_pages(pages, per_type=1) == ["index.html", "a/1/index.html"]


def test_chunk_spreads_items_across_chunks():
    assert chunk([1, 2, 3], 2) == [[1, 3], [2]]


def test_diff_styles_lists_changed_properties():
    assert diff_styles("color:red\nwidth:1px", "color:blue\nwidth:1px") == [
        "color: red -> blue"
    ]


def test_diff_at_rules_lists_removed_and_added_rules():
    assert diff_at_rules(Counter(["a"]), Counter(["b"])) == [
        ("stylesheets", "rules", "- a"),
        ("stylesheets", "rules", "+ b"),
    ]


def test_diff_slices_returns_none_for_equal_images():
    before = [Image.new("RGB", (10, 10), "white")]
    after = [Image.new("RGB", (10, 10), "white")]
    assert diff_slices(before, after) is None


def test_diff_slices_reports_where_images_differ():
    before = [Image.new("RGB", (10, 10), "white")]
    after = Image.new("RGB", (10, 10), "white")
    after.putpixel((3, 4), (0, 0, 0))
    assert diff_slices(before, [after]) == "slice 0 differs in (3, 4, 4, 5)"


def test_page_features_lists_elements_classes_and_parents():
    content = '<html><body><div class="card b a"><a href="x" id="y">text</a></div></body></html>'
    assert page_features(content) == {
        "html",
        "body",
        "html > body",
        "div.a.b.card",
        "body > div.a.b.card",
        "a",
        "div.a.b.card > a",
    }


def test_page_features_ignores_repetition_and_ignored_attributes():
    single = '<html><body><p class="x" data-a="1">one</p></body></html>'
    repeated = '<html><body><p class="x" data-a="2">one</p><p class="x" data-a="3">two</p></body></html>'
    assert page_features(single) == page_features(repeated)
    assert "p.x[data-a]" in page_features(single)


def test_representative_pages_keeps_pages_which_differ_only_in_inline_style(tmp_path):
    before, after = tmp_path / "before", tmp_path / "after"
    before.mkdir()
    after.mkdir()
    for name in ["x.html", "y.html"]:
        (before / name).write_text('<p style="order: 1">text</p>')
    (after / "x.html").write_text('<p style="order: 1">text</p>')
    (after / "y.html").write_text('<p style="order: 2">text</p>')

    assert representative_pages(before, after, ["x.html", "y.html"]) == [
        "x.html",
        "y.html",
    ]


def test_choose_pages_takes_one_of_identical_structures():
    features = {"x": frozenset({"1"}), "y": frozenset({"1"})}
    assert choose_pages(features) == ["x"]


def test_choose_pages_covers_every_feature_greedily():
    features = {
        "a": frozenset({"1", "2"}),
        "b": frozenset({"2", "3"}),
        "c": frozenset({"3"}),
        "d": frozenset({"1", "2"}),
    }
    assert choose_pages(features) == ["a", "b"]


def test_representative_pages_keeps_pages_which_differ_only_after(tmp_path):
    before, after = tmp_path / "before", tmp_path / "after"
    before.mkdir()
    after.mkdir()
    for name in ["x.html", "y.html"]:
        (before / name).write_text('<p class="a">text</p>')
    (after / "x.html").write_text('<p class="a">text</p>')
    (after / "y.html").write_text('<p class="b">text</p>')

    assert representative_pages(before, after, ["x.html", "y.html"]) == [
        "x.html",
        "y.html",
    ]


@pytest.mark.parametrize(
    "content, pattern",
    [
        ("<p></p>", "nothing"),
        ('<meta http-equiv="refresh" content="0">', "."),
    ],
)
def test_list_pages_fails_when_there_is_nothing_to_compare(tmp_path, content, pattern):
    (tmp_path / "index.html").write_text(content)

    with pytest.raises(click.ClickException, match="No pages to compare"):
        list_pages(tmp_path, tmp_path, pattern, sample=False)


@pytest.mark.parametrize(
    "command, difference, exit_code",
    [
        ("styles", ("index.html", 1280, "p { color: red -> blue }"), 1),
        ("styles", None, 0),
        ("screenshots", "index.html @1280: slice 0 differs", 1),
        ("screenshots", None, 0),
        ("check", ("index.html", "1280", "p { color: red -> blue }"), 1),
        ("check", None, 0),
    ],
)
def test_commands_fail_when_pages_differ(
    monkeypatch, tmp_path, command, difference, exit_code
):
    results = [[difference] if difference else []]
    executor = SimpleNamespace(map=lambda job, chunks: results)
    monkeypatch.setattr(compare.os, "nice", lambda increment: None)
    monkeypatch.setattr(compare, "list_pages", lambda *args, **kwargs: ["index.html"])
    monkeypatch.setattr(compare, "list_properties", lambda *args: ([], []))
    monkeypatch.setattr(compare, "list_at_rules", lambda *args: Counter())
    monkeypatch.setattr(compare, "worker_pool", lambda workers: nullcontext(executor))
    (tmp_path / "index.html").write_text("<p></p>")
    args = [command, str(tmp_path), str(tmp_path)]
    if command == "screenshots":
        args += ["--output", str(tmp_path / "output")]

    assert CliRunner().invoke(compare.main, args).exit_code == exit_code


def test_hash_urls_replaces_urls_with_hashes_of_contents(tmp_path):
    (tmp_path / "fonts").mkdir()
    (tmp_path / "fonts" / "a b.woff").write_bytes(b"font")
    css = 'src: url("../fonts/a%20b.woff?v=1"), url("data:font/woff;base64,AA")'

    assert hash_urls(css, "http://site.test/css/index.css", tmp_path) == (
        f'src: url("{hashlib.md5(b"font").hexdigest()}"), '
        'url("data:font/woff;base64,AA")'
    )


SMALL = Measurement("375", 375)

WIDE = Measurement("1280")


@pytest.mark.parametrize(
    "attempts, measured, expected",
    [
        pytest.param([[]], [2], [], id="same"),
        pytest.param(
            [[(WIDE, "a"), (WIDE, "b")], []], [2, 1], [], id="differs only once"
        ),
        pytest.param(
            [[(WIDE, "a")]] * 4,
            [2, 1, 1, 1],
            [("index.html", "1280", "a")],
            id="keeps differing",
        ),
    ],
)
def test_check_pages_compares_differing_pages_again(
    monkeypatch, attempts, measured, expected
):
    counts = []
    results = iter(attempts)

    def check_page(pages, url, measurements, properties, state_properties):
        counts.append(len(measurements))
        return next(results)

    browser = SimpleNamespace(close=lambda: None)
    monkeypatch.setattr(compare, "sync_playwright", lambda: nullcontext())
    monkeypatch.setattr(compare, "launch_browser", lambda *args: browser)
    monkeypatch.setattr(compare, "open_pages", lambda *args: [])
    monkeypatch.setattr(compare, "start_page", lambda url: None)
    monkeypatch.setattr(compare, "stop_timer", lambda: None)
    monkeypatch.setattr(compare, "check_page", check_page)
    monkeypatch.setattr(compare, "CHECK_MEASUREMENTS", [SMALL, WIDE])

    assert check_pages(None, None, [], [], ["index.html"]) == expected
    assert counts == measured


def build_pages(tmp_path, before: str, after: str, body: str):
    roots = [tmp_path / "before", tmp_path / "after"]
    for root, css in zip(roots, (before, after)):
        root.mkdir()
        (root / "index.css").write_text(css)
        (root / "index.html").write_text(
            f'<!DOCTYPE html><link rel="stylesheet" href="index.css">{body}'
        )
    return roots


def check_builds(before, after):
    properties, state_properties = list_properties([before, after], "chromium")
    return check_pages(before, after, properties, state_properties, ["index.html"])


def test_check_pages_reports_a_color_which_differs_in_a_real_browser(tmp_path):
    before, after = build_pages(
        tmp_path,
        "a:hover { color: #f00 }",
        "a:hover { color: #00f }",
        "<a href='#'>x</a>",
    )

    differences = check_builds(before, after)

    assert ("index.html", "hover") in {(url, where) for url, where, _ in differences}
    assert all("rgb(255, 0, 0) -> rgb(0, 0, 255)" in key for *_, key in differences)


def test_check_pages_reports_an_inline_style_which_no_stylesheet_sets(tmp_path):
    before, after = build_pages(
        tmp_path,
        "",
        "",
        '<p style="letter-spacing: 1px">x</p>',
    )
    page = after / "index.html"
    page.write_text(page.read_text().replace("1px", "2px"))

    differences = check_builds(before, after)

    assert any("letter-spacing: 1px -> 2px" in key for *_, key in differences)


@pytest.mark.parametrize("command", ["styles", "screenshots"])
def test_commands_reject_unknown_browser(monkeypatch, tmp_path, command):
    monkeypatch.setattr(compare.os, "nice", lambda increment: None)
    args = [command, str(tmp_path), str(tmp_path), "--browser", "netscape"]
    if command == "screenshots":
        args += ["--output", str(tmp_path / "output")]

    result = CliRunner().invoke(compare.main, args)

    assert "'netscape' is not one of 'chromium', 'firefox', 'webkit'" in result.output


def test_compare_styles_reports_differences_as_text(tmp_path):
    before, after = build_pages(
        tmp_path, "p { order: 1 }", "p { order: 2 }", "<p>x</p>"
    )

    differences = compare_styles(
        before, after, "chromium", (375,), "none", "", ["order"], ["index.html"]
    )

    assert differences == [("index.html", "375", "p { order: 1 -> 2 }")]


def test_compare_launches_the_chromium_given_by_the_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("JG_CHROMIUM_EXECUTABLE_PATH", str(tmp_path / "nothing"))

    with pytest.raises(PlaywrightError, match="nothing"):
        list_properties([tmp_path], "chromium")


def test_compare_fails_on_a_page_which_never_finishes(monkeypatch, tmp_path):
    monkeypatch.setattr(compare, "PAGE_TIMEOUT", 2)
    before, after = build_pages(tmp_path, "", "", "<script>while(true){}</script>")

    with pytest.raises(TimeoutError, match="index.html didn't finish in 2 seconds"):
        compare_styles(
            before, after, "chromium", (375,), "none", "", ["order"], ["index.html"]
        )


def test_compare_screenshots_saves_pages_which_differ(tmp_path):
    before, after = build_pages(
        tmp_path,
        "body { background: #f00 }",
        "body { background: #00f }",
        "<p>x</p>",
    )

    lines = compare_screenshots(
        before, after, "chromium", (375,), tmp_path, ["index.html"]
    )

    with Image.open(tmp_path / "index-chromium-375.png") as image:
        colors = [image.getpixel((0, 0)), image.getpixel((375, 0))]
    assert (lines, image.size[0], colors) == (
        ["index.html @375: slice 0 differs in (0, 0, 375, 900)"],
        750,
        [(255, 0, 0), (0, 0, 255)],
    )


def test_summarize_differences_counts_kinds_with_an_example_page():
    differences = [
        ("a.html", "375", "p { order: 1 -> 2 }"),
        ("b.html", "hover", "a { color: red -> blue }"),
        ("b.html", "1280", "a { color: red -> blue }"),
    ]

    assert summarize_differences(differences, limit=40) == (
        [
            "2x a { color: red -> blue }   [b.html @hover]",
            "1x p { order: 1 -> 2 }   [a.html @375]",
        ],
        {"a.html", "b.html"},
    )


def test_summarize_differences_says_how_many_kinds_are_left_out():
    differences = [("a.html", "375", key) for key in ["x", "y", "z"]]

    assert summarize_differences(differences, limit=1) == (
        ["1x x   [a.html @375]", "and 2 more kinds of differences"],
        {"a.html"},
    )
