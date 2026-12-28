import os
import shutil
import subprocess
from pathlib import Path

import pytest

from jg.coop.cli.tidy import STYLELINT_PATHS


HOOK = Path(__file__).parent.parent / ".githooks" / "pre-commit"

CSS_PATH = "src/jg/coop/css/standout.css"

TEMPLATE_PATH = "src/jg/coop/web/docs/index.jinja"

# What the linter needs next to the linted files
SETUP_PATHS = [".stylelintrc", "stylelint-plugin/index.js", "package.json"]

NPX_STUB = """#!/usr/bin/env bash
cp -R . "$SEEN_DIR"
printf '%s\\n' "$@" > "$SEEN_ARGS"
exit "$NPX_EXIT_CODE"
"""


class Repo:
    def __init__(self, path: Path):
        self.path = path / "repo"
        self.seen_path = path / "seen"
        self.seen_args = path / "seen-args.txt"
        bin_path = path / "bin"
        bin_path.mkdir()
        stub = bin_path / "npx"
        stub.write_text(NPX_STUB)
        stub.chmod(0o755)
        # Neither the user's git config nor variables set by a running hook may apply
        self.env = {
            name: value
            for name, value in os.environ.items()
            if not name.startswith("GIT_")
        } | {
            "PATH": f"{bin_path}{os.pathsep}{os.environ['PATH']}",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_SYSTEM": os.devnull,
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
            "SEEN_DIR": str(self.seen_path),
            "SEEN_ARGS": str(self.seen_args),
        }
        self.path.mkdir()
        self.git("init", "--quiet")
        self.write(CSS_PATH, ".committed {}\n")
        self.write(TEMPLATE_PATH, "<p></p>\n")
        self.write("README.md", "Hello\n")
        for name in SETUP_PATHS:
            self.write(name, "{}\n")
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "initial")
        self.write("node_modules/stylelint/package.json", "{}\n")

    def git(self, *args: str):
        subprocess.run(["git", *args], cwd=self.path, env=self.env, check=True)

    def write(self, name: str, text: str):
        path = self.path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def stage(self, name: str, text: str):
        self.write(name, text)
        self.git("add", name)

    def run_hook(self, npx_exit_code: int = 0, **env_vars: str) -> int:
        env = self.env | {"NPX_EXIT_CODE": str(npx_exit_code)} | env_vars
        process = subprocess.run([str(HOOK)], cwd=self.path, env=env, check=False)
        return process.returncode

    def run_hook_with_stderr(self) -> tuple[int, str]:
        process = subprocess.run(
            [str(HOOK)],
            cwd=self.path,
            env=self.env | {"NPX_EXIT_CODE": "0"},
            capture_output=True,
            text=True,
            check=False,
        )
        return process.returncode, process.stderr

    @property
    def is_linted(self) -> bool:
        return self.seen_path.exists()

    def read_seen(self, name: str) -> str:
        """Returns a file as the linter saw it"""
        return (self.seen_path / name).read_text()


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    return Repo(tmp_path)


def test_pre_commit_lints_css_as_staged(repo: Repo):
    repo.stage(CSS_PATH, ".staged {}\n")
    repo.write(CSS_PATH, ".on-disk {}\n")

    assert repo.run_hook() == 0
    assert repo.read_seen(CSS_PATH) == ".staged {}\n"


def test_pre_commit_lints_templates_as_staged(repo: Repo):
    repo.stage(TEMPLATE_PATH, "<p class='staged'></p>\n")
    repo.write(TEMPLATE_PATH, "<p class='on-disk'></p>\n")

    assert repo.run_hook() == 0
    assert repo.read_seen(TEMPLATE_PATH) == "<p class='staged'></p>\n"


def test_pre_commit_lints_css_when_a_template_with_non_ascii_name_is_staged(
    repo: Repo,
):
    name = "src/jg/coop/web/docs/příběh.jinja"
    repo.stage(name, "<p></p>\n")

    assert repo.run_hook() == 0
    assert repo.read_seen(name) == "<p></p>\n"


def test_pre_commit_lints_the_same_files_as_cli(repo: Repo):
    repo.stage(CSS_PATH, ".staged {}\n")
    repo.run_hook()

    assert repo.seen_args.read_text().splitlines() == [
        "--no-install",
        "stylelint",
        *STYLELINT_PATHS,
    ]


def test_pre_commit_lints_css_when_only_a_template_is_staged(repo: Repo):
    repo.stage(TEMPLATE_PATH, "<div></div>\n")

    assert repo.run_hook() == 0
    assert repo.is_linted


def test_pre_commit_lints_css_when_a_template_is_deleted(repo: Repo):
    repo.git("rm", "--quiet", TEMPLATE_PATH)

    assert repo.run_hook() == 0
    assert repo.is_linted


@pytest.mark.parametrize("name", SETUP_PATHS)
def test_pre_commit_lints_with_the_setup_of_the_linter(repo: Repo, name: str):
    repo.stage(CSS_PATH, ".staged {}\n")

    assert repo.run_hook() == 0
    assert (repo.seen_path / name).is_file()


def test_pre_commit_lints_with_the_installed_packages(repo: Repo):
    repo.stage(CSS_PATH, ".staged {}\n")

    assert repo.run_hook() == 0
    assert (repo.seen_path / "node_modules" / "stylelint" / "package.json").is_file()


@pytest.mark.parametrize("name", SETUP_PATHS)
def test_pre_commit_lints_css_when_only_the_setup_is_staged(repo: Repo, name: str):
    repo.stage(name, "[]\n")

    assert repo.run_hook() == 0
    assert repo.read_seen(name) == "[]\n"


def test_pre_commit_asks_to_install_missing_packages(repo: Repo):
    shutil.rmtree(repo.path / "node_modules")
    repo.stage(CSS_PATH, ".staged {}\n")

    code, stderr = repo.run_hook_with_stderr()

    assert (code, "Run npm ci first" in stderr, repo.is_linted) == (1, True, False)


def test_pre_commit_skips_unrelated_files(repo: Repo):
    repo.stage("README.md", "Ahoj\n")

    assert repo.run_hook(npx_exit_code=1) == 0
    assert not repo.is_linted


def test_pre_commit_fails_when_linter_fails(repo: Repo):
    repo.stage(CSS_PATH, ".staged {}\n")

    assert repo.run_hook(npx_exit_code=2) == 2


def test_pre_commit_fails_when_staged_files_cannot_be_listed(
    repo: Repo, tmp_path: Path
):
    index = tmp_path / "broken-index"
    index.write_text("not an index")

    assert repo.run_hook(GIT_INDEX_FILE=str(index)) != 0
    assert not repo.is_linted
