from pathlib import Path

from textual_plus.app import relative_workspace_path


def test_relative_workspace_path_uses_workspace_relative_value() -> None:
    workspace = Path("/tmp/project")
    path = workspace / "src" / "main.py"

    assert relative_workspace_path(workspace, path) == "src/main.py"


def test_relative_workspace_path_falls_back_to_absolute_path() -> None:
    workspace = Path("/tmp/project")
    path = Path("/tmp/other/main.py")

    assert relative_workspace_path(workspace, path) == "/tmp/other/main.py"
