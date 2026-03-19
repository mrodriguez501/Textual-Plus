from pathlib import Path

from textual_plus.services.buffers import Buffer
from textual_plus.widgets.editor import EditorView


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
