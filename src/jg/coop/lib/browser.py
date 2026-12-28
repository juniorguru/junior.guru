import os

from playwright.sync_api import Browser, Playwright


def launch_browser(playwright: Playwright, name: str = "chromium") -> Browser:
    """
    Launches a browser for tools and tests

    JG_CHROMIUM_EXECUTABLE_PATH allows using a Chromium build other than the one
    pinned by playwright, as cloud sessions do.
    """
    options = {}
    if name == "chromium" and (path := os.getenv("JG_CHROMIUM_EXECUTABLE_PATH")):
        options["executable_path"] = path
    return getattr(playwright, name).launch(**options)
