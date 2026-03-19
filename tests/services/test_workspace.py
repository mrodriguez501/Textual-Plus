from pathlib import Path

import pytest

from textual_plus.services.workspace import (
    WorkspaceState,
    create_file,
    create_folder,
    delete_path,
    move_path,
    rename_path,
)


def test_create_file_uses_base_directory(tmp_path: Path) -> None:
    folder = tmp_path / "src"
    folder.mkdir()

    created = create_file(tmp_path, "main.py", base_dir=folder)

    assert created == folder / "main.py"
    assert created.exists()


def test_create_folder_requires_existing_parent(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Parent folder does not exist"):
        create_folder(tmp_path, "missing/nested")


def test_rename_path_rejects_nested_names(tmp_path: Path) -> None:
    sample = tmp_path / "sample.py"
    sample.write_text("x = 1\n", encoding="utf-8")

    with pytest.raises(ValueError, match="single file or folder name"):
        rename_path(tmp_path, sample, "nested/sample.py")


def test_move_path_moves_file_into_existing_directory(tmp_path: Path) -> None:
    source = tmp_path / "draft.py"
    destination_dir = tmp_path / "pkg"
    source.write_text("x = 1\n", encoding="utf-8")
    destination_dir.mkdir()

    moved = move_path(tmp_path, source, "pkg")

    assert moved == destination_dir / "draft.py"
    assert moved.exists()
    assert not source.exists()


def test_move_path_rejects_moving_folder_into_itself(tmp_path: Path) -> None:
    source = tmp_path / "pkg"
    source.mkdir()

    with pytest.raises(ValueError, match="inside itself"):
        move_path(tmp_path, source, "pkg/nested")


def test_delete_path_removes_directories(tmp_path: Path) -> None:
    folder = tmp_path / "pkg"
    child = folder / "main.py"
    folder.mkdir()
    child.write_text("print('hi')\n", encoding="utf-8")

    delete_path(tmp_path, folder)

    assert not folder.exists()


def test_workspace_state_ignores_default_and_custom_patterns(tmp_path: Path) -> None:
    state = WorkspaceState(root=tmp_path, extra_ignored_patterns=("logs/**",))

    assert state.should_ignore(tmp_path / ".git" / "config") is True
    assert state.should_ignore(tmp_path / "__pycache__" / "main.pyc") is True
    assert state.should_ignore(tmp_path / "logs" / "app.log") is True
    assert state.should_ignore(tmp_path / "src" / "main.py") is False


def test_create_file_rejects_ignored_target(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="ignored by the workspace"):
        create_file(tmp_path, ".git/config", should_ignore=WorkspaceState(root=tmp_path).should_ignore)


def test_move_path_rejects_ignored_destination(tmp_path: Path) -> None:
    source = tmp_path / "draft.py"
    source.write_text("x = 1\n", encoding="utf-8")

    with pytest.raises(ValueError, match="ignored by the workspace"):
        move_path(
            tmp_path,
            source,
            ".git/draft.py",
            should_ignore=WorkspaceState(root=tmp_path).should_ignore,
        )
