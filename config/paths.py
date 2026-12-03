"""Project paths, computed once.

The project root is found by searching upward from this file for ``pyproject.toml``,
so the result does not depend on where this file sits or on the current working
directory. Every module that needs a path in the repository imports it from here,
so moving a folder means changing one line.
"""

from pathlib import Path

ROOT_MARKER = "pyproject.toml"
"""File that marks the repository root."""


def find_project_root(start: Path) -> Path:
    """Return the nearest folder at or above ``start`` that contains :data:`ROOT_MARKER`.

    Args:
        start: File or folder to start the search from.

    Returns:
        The absolute path of the project root.

    Raises:
        FileNotFoundError: When no folder up to the filesystem root contains the marker.

    Example:
        >>> find_project_root(Path(__file__)) == PROJECT_ROOT
        True
    """
    start = start.resolve()
    for folder in (start, *start.parents):
        if (folder / ROOT_MARKER).is_file():
            return folder
    raise FileNotFoundError(f"No {ROOT_MARKER} found in {start} or any folder above it")


PROJECT_ROOT = find_project_root(Path(__file__))
"""Absolute path of the repository root."""

PROFILES_DIR = PROJECT_ROOT / "config" / "profiles"
"""Folder that holds one ``<name>.yaml`` file per profile."""

DATA_DIR = PROJECT_ROOT / "data"
"""Folder that holds the test data files."""
