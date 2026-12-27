from collections import Counter
from contextlib import nullcontext
from types import SimpleNamespace

import click
import peewee
import pytest
from click.testing import CliRunner
from PIL import Image

from jg.coop.cli import compare
from jg.coop.cli.compare import (
    choose_pages,
    chunk,
    diff_at_rules,
    diff_slices,
    diff_styles,
    force_states,
    list_pages,
    page_features,
    representative_pages,
    sample_pages,
    seed_randomness,
)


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
    ],
)
def test_commands_fail_when_pages_differ(
    monkeypatch, tmp_path, command, difference, exit_code
):
    results = [[difference] if difference else []]
    executor = SimpleNamespace(map=lambda job, chunks: results)
    monkeypatch.setattr(compare.os, "nice", lambda increment: None)
    monkeypatch.setattr(compare, "list_pages", lambda *args: ["index.html"])
    monkeypatch.setattr(compare, "list_properties", lambda *args: ([], []))
    monkeypatch.setattr(compare, "worker_pool", lambda workers: nullcontext(executor))
    args = [command, str(tmp_path), str(tmp_path)]
    if command == "screenshots":
        args += ["--output", str(tmp_path / "output")]

    assert CliRunner().invoke(compare.main, args).exit_code == exit_code
