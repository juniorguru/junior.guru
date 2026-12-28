import re
import subprocess
import sys
from pathlib import Path


def test_browser_is_reused_and_closes_before_async_tests(tmp_path: Path) -> None:
    """
    Runs two web modules, an async test, then another web module in one process

    An open browser keeps an event loop running, which breaks async tests. The cache
    is in a temporary folder, so that --ff doesn't change the order.
    """
    process = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "--setup-show",
            "-o",
            f"cache_dir={tmp_path}",
            "tests/web/misc/test_discord_dialog.py::test_link_opens_dialog",
            "tests/web/misc/test_email_form.py::test_reset_shows_form",
            "tests/test_lib_cache.py::test_cache_results",
            "tests/web/misc/test_github_profile_form.py::test_opens_issue_with_username",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert process.returncode == 0, process.stdout + process.stderr
    assert "4 passed" in process.stdout
    assert len(re.findall(r"SETUP +[A-Z] browser\b", process.stdout)) == 2, (
        process.stdout
    )
