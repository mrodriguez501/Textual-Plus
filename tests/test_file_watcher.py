from watchdog.events import (
    DirCreatedEvent,
    FileCreatedEvent,
    FileDeletedEvent,
    FileModifiedEvent,
    FileMovedEvent,
)

from textual_plus.services.file_watcher import WorkspaceChangeHandler


def test_workspace_change_handler_triggers_for_tree_changes() -> None:
    calls: list[str] = []
    handler = WorkspaceChangeHandler(lambda: calls.append("changed"))

    handler.on_created(FileCreatedEvent("/tmp/example.py"))
    handler.on_created(DirCreatedEvent("/tmp/new-folder"))
    handler.on_deleted(FileDeletedEvent("/tmp/example.py"))
    handler.on_moved(FileMovedEvent("/tmp/example.py", "/tmp/renamed.py"))

    assert calls == ["changed", "changed", "changed", "changed"]


def test_workspace_change_handler_ignores_modified_events() -> None:
    calls: list[str] = []
    handler = WorkspaceChangeHandler(lambda: calls.append("changed"))

    handler.on_modified(FileModifiedEvent("/tmp/example.py"))

    assert calls == []


def test_workspace_change_handler_ignores_excluded_paths() -> None:
    calls: list[str] = []
    handler = WorkspaceChangeHandler(
        lambda: calls.append("changed"),
        should_ignore=lambda path: ".git" in path.parts or path.name == "ignored.py",
    )

    handler.on_created(FileCreatedEvent("/tmp/.git"))
    handler.on_deleted(FileDeletedEvent("/tmp/ignored.py"))
    handler.on_moved(FileMovedEvent("/tmp/.git/index", "/tmp/.git/index.lock"))

    assert calls == []
