from __future__ import annotations

import tomllib
from pathlib import Path

from textual_plus import __version__


def test_pyproject_metadata_matches_package_version() -> None:
    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    metadata = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    project = metadata["project"]

    assert project["name"] == "textual-plus"
    assert project["version"] == __version__
    assert project["readme"] == "README.md"
    assert project["license"] == "MIT"
    assert project["scripts"]["textual-plus"] == "textual_plus.app:main"
    assert "test" in project["optional-dependencies"]
    assert "dev" in project["optional-dependencies"]
    assert "setuptools>=69.0" in project["optional-dependencies"]["dev"]
