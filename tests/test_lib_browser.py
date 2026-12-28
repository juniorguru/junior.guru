from types import SimpleNamespace

import pytest

from jg.coop.lib.browser import launch_browser


def fake_playwright() -> SimpleNamespace:
    """Returns a playwright whose browsers are the options they're launched with"""
    browser_type = SimpleNamespace(launch=lambda **options: options)
    return SimpleNamespace(chromium=browser_type, firefox=browser_type)


@pytest.mark.parametrize(
    "name, path, options",
    [
        ("chromium", "/opt/chromium", {"executable_path": "/opt/chromium"}),
        ("chromium", "", {}),
        ("chromium", None, {}),
        ("firefox", "/opt/chromium", {}),
    ],
)
def test_launch_browser_uses_given_chromium(monkeypatch, name, path, options):
    if path is None:
        monkeypatch.delenv("JG_CHROMIUM_EXECUTABLE_PATH", raising=False)
    else:
        monkeypatch.setenv("JG_CHROMIUM_EXECUTABLE_PATH", path)

    assert launch_browser(fake_playwright(), name) == options
