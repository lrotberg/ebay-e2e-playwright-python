"""Unit tests for find_project_root: the nearest folder holding the marker file wins."""

from pathlib import Path

import allure
import pytest

import config.paths as paths_module
from config.paths import PROJECT_ROOT, ROOT_MARKER, find_project_root

pytestmark = [pytest.mark.unit, allure.feature("Paths")]

TEST_MARKER = "test-root.marker"
"""A marker name no real folder has, so the search cannot reach a real pyproject.toml."""


@pytest.fixture(autouse=True)
def unique_marker(monkeypatch: pytest.MonkeyPatch) -> None:
    """Search for :data:`TEST_MARKER` instead of ``pyproject.toml`` during these tests."""
    monkeypatch.setattr(paths_module, "ROOT_MARKER", TEST_MARKER)


def make_root(folder: Path) -> Path:
    """Create ``folder`` with the test marker in it and return it."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / TEST_MARKER).touch()
    return folder


def test_finds_root_from_a_deeply_nested_file(tmp_path: Path) -> None:
    root = make_root(tmp_path / "project")
    nested_file = root / "a" / "b" / "c" / "module.py"
    nested_file.parent.mkdir(parents=True)
    nested_file.touch()

    assert find_project_root(nested_file) == root.resolve()


def test_start_folder_that_holds_the_marker_is_the_root(tmp_path: Path) -> None:
    root = make_root(tmp_path / "project")

    assert find_project_root(root) == root.resolve()


def test_nearest_marker_wins(tmp_path: Path) -> None:
    make_root(tmp_path / "outer")
    inner = make_root(tmp_path / "outer" / "inner")

    assert find_project_root(inner / "module.py") == inner.resolve()


def test_missing_marker_is_reported(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match=TEST_MARKER):
        find_project_root(tmp_path)


def test_real_project_root_holds_pyproject_and_this_package() -> None:
    assert ROOT_MARKER == "pyproject.toml"
    assert (PROJECT_ROOT / ROOT_MARKER).is_file()
    assert (PROJECT_ROOT / "config" / "paths.py").is_file()
