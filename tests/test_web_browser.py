import subprocess
import sys
from pathlib import Path


def test_browser_closes_before_async_tests(tmp_path: Path):
    """
    Runs an async test between two browser tests in a single process

    An open browser keeps an event loop running, which breaks async tests. The cache
    is in a temporary folder, so that --ff doesn't change the order.
    """
    process = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-o",
            f"cache_dir={tmp_path}",
            "tests/web/misc/test_discord_dialog.py::test_link_opens_dialog",
            "tests/test_lib_cache.py::test_cache_results",
            "tests/web/misc/test_github_profile_form.py::test_opens_issue_with_username",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert process.returncode == 0, process.stdout
    assert "3 passed" in process.stdout
