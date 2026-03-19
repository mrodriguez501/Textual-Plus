from pathlib import Path

from textual_plus.services.buffers import Buffer
from textual_plus.widgets.editor import EditorView


class TabsStub:
    def update_tabs(self, *args, **kwargs) -> None:
        pass


def test_close_current_blocks_dirty_buffer() -> None:
    editor = EditorView()
    editor.buffers = [Buffer(path=Path("notes.txt"), text="draft", dirty=True)]
    editor.current_index = 0

    messages: list[str] = []
    editor.post_message = lambda message: messages.append(message.text)  # type: ignore[assignment]

    assert editor.close_current() is False
    assert editor.current_index == 0
    assert editor.buffers[0].dirty is True
    assert messages[-1] == "Unsaved changes in notes.txt; save or discard before closing."


def test_close_path_blocks_dirty_buffer_delete() -> None:
    path = Path("notes.txt")
    editor = EditorView()
    editor.buffers = [Buffer(path=path, text="draft", dirty=True)]
    editor.current_index = 0

    messages: list[str] = []
    editor.post_message = lambda message: messages.append(message.text)  # type: ignore[assignment]

    assert editor.close_path(path) is False
    assert len(editor.buffers) == 1
    assert messages[-1] == "Unsaved changes in notes.txt; save or discard before deleting."


def test_is_path_dirty_tracks_open_buffer_state() -> None:
    clean = Path("clean.py")
    dirty = Path("dirty.py")
    editor = EditorView()
    editor.buffers = [
        Buffer(path=clean, text="print('ok')", dirty=False),
        Buffer(path=dirty, text="print('draft')", dirty=True),
    ]
    editor.current_index = 0

    assert editor.is_path_dirty(clean) is False
    assert editor.is_path_dirty(dirty) is True


def test_new_file_creates_untitled_buffer() -> None:
    editor = EditorView()
    switched: list[int] = []
    editor._switch_to = lambda index: switched.append(index)  # type: ignore[assignment]

    buffer = editor.new_file(text="draft")

    assert buffer.path is None
    assert buffer.name == "untitled"
    assert editor.buffers == [buffer]
    assert switched == [0]


def test_save_current_as_updates_path_and_clears_dirty(tmp_path: Path) -> None:
    editor = EditorView()
    target = tmp_path / "draft.py"
    buffer = Buffer(path=None, text="print('hi')", dirty=True)
    buffer.saved_text = ""
    editor.buffers = [buffer]
    editor.current_index = 0
    editor._sync_from_editor = lambda: None  # type: ignore[assignment]
    editor.query_one = lambda selector, *args, **kwargs: TabsStub() if selector == "#editor-tabs" else None  # type: ignore[assignment]

    messages: list[str] = []
    editor.post_message = lambda message: messages.append(getattr(message, "text", buffer.path.name if buffer.path else ""))  # type: ignore[assignment]

    assert editor.save_current_as(target) is True
    assert buffer.path == target
    assert target.read_text(encoding="utf-8") == "print('hi')"
    assert buffer.dirty is False
    assert buffer.saved_text == "print('hi')"
    assert messages[-1] == "Saved as draft.py"


def test_save_current_as_blocks_overwriting_another_file(tmp_path: Path) -> None:
    editor = EditorView()
    target = tmp_path / "draft.py"
    target.write_text("existing", encoding="utf-8")
    buffer = Buffer(path=None, text="print('hi')", dirty=True)
    editor.buffers = [buffer]
    editor.current_index = 0
    editor._sync_from_editor = lambda: None  # type: ignore[assignment]
    editor.query_one = lambda selector, *args, **kwargs: TabsStub() if selector == "#editor-tabs" else None  # type: ignore[assignment]

    messages: list[str] = []
    editor.post_message = lambda message: messages.append(message.text)  # type: ignore[assignment]

    assert editor.save_current_as(target) is False
    assert target.read_text(encoding="utf-8") == "existing"
    assert messages[-1] == "draft.py already exists; choose a different file name."


def test_save_current_as_blocks_directory_target(tmp_path: Path) -> None:
    editor = EditorView()
    target = tmp_path / "folder"
    target.mkdir()
    buffer = Buffer(path=None, text="print('hi')", dirty=True)
    editor.buffers = [buffer]
    editor.current_index = 0
    editor._sync_from_editor = lambda: None  # type: ignore[assignment]
    editor.query_one = lambda selector, *args, **kwargs: TabsStub() if selector == "#editor-tabs" else None  # type: ignore[assignment]

    messages: list[str] = []
    editor.post_message = lambda message: messages.append(message.text)  # type: ignore[assignment]

    assert editor.save_current_as(target) is False
    assert messages[-1] == "folder is a folder; choose a file path instead."


def test_save_current_blocks_external_change(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("disk", encoding="utf-8")
    buffer = Buffer(path=path, text="draft")
    buffer.text = "local draft"
    buffer.saved_text = "disk"
    buffer.dirty = True
    path.write_text("changed externally", encoding="utf-8")

    editor = EditorView()
    editor.buffers = [buffer]
    editor.current_index = 0
    editor._sync_from_editor = lambda: None  # type: ignore[assignment]
    editor.query_one = lambda selector, *args, **kwargs: TabsStub() if selector == "#editor-tabs" else None  # type: ignore[assignment]

    messages: list[str] = []
    editor.post_message = lambda message: messages.append(message.text)  # type: ignore[assignment]

    editor.save_current()

    assert path.read_text(encoding="utf-8") == "changed externally"
    assert messages[-1] == "notes.txt changed on disk; revert or Save As before saving."


def test_save_current_blocks_missing_file(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("disk", encoding="utf-8")
    buffer = Buffer(path=path, text="draft")
    buffer.text = "local draft"
    buffer.saved_text = "disk"
    buffer.dirty = True
    path.unlink()

    editor = EditorView()
    editor.buffers = [buffer]
    editor.current_index = 0
    editor._sync_from_editor = lambda: None  # type: ignore[assignment]
    editor.query_one = lambda selector, *args, **kwargs: TabsStub() if selector == "#editor-tabs" else None  # type: ignore[assignment]

    messages: list[str] = []
    editor.post_message = lambda message: messages.append(message.text)  # type: ignore[assignment]

    editor.save_current()

    assert messages[-1] == "notes.txt is missing on disk; revert or Save As before saving."


def test_revert_current_reloads_external_change(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("version 1", encoding="utf-8")
    buffer = Buffer(path=path, text="version 1")
    buffer.text = "local edit"
    buffer.saved_text = "version 1"
    buffer.dirty = True
    path.write_text("version 2", encoding="utf-8")

    editor = EditorView()
    editor.buffers = [buffer]
    editor.current_index = 0
    editor.query_one = lambda selector, *args, **kwargs: TabsStub() if selector == "#editor-tabs" else None  # type: ignore[assignment]
    editor._switch_to = lambda index: None  # type: ignore[assignment]

    messages: list[str] = []
    editor.post_message = lambda message: messages.append(message.text)  # type: ignore[assignment]

    assert editor.revert_current() is True
    assert buffer.text == "version 2"
    assert buffer.saved_text == "version 2"
    assert buffer.dirty is False
    assert messages[-1] == "Reloaded notes.txt from disk."


def test_refresh_open_buffers_marks_missing_and_external_state(tmp_path: Path) -> None:
    changed = tmp_path / "changed.txt"
    missing = tmp_path / "missing.txt"
    changed.write_text("one", encoding="utf-8")
    missing.write_text("gone soon", encoding="utf-8")

    changed_buffer = Buffer(path=changed, text="one")
    missing_buffer = Buffer(path=missing, text="gone soon")
    changed.write_text("two", encoding="utf-8")
    missing.unlink()

    editor = EditorView()
    editor.buffers = [changed_buffer, missing_buffer]
    editor.current_index = 0
    editor.query_one = lambda selector, *args, **kwargs: TabsStub() if selector == "#editor-tabs" else None  # type: ignore[assignment]

    editor.refresh_open_buffers()

    assert changed_buffer.externally_changed is True
    assert missing_buffer.missing_on_disk is True
