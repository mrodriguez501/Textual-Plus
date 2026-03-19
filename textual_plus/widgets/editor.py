from __future__ import annotations

from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.message import Message
from textual.widgets import Static, TextArea

from textual_plus.services.buffers import Buffer
from textual_plus.services.files import read_text_file, write_text_file
from textual_plus.services.syntax import detect_language
from textual_plus.widgets.editor_tabs import EditorTabs


class EditorView(Vertical):
    class BufferActivated(Message):
        def __init__(self, buffer: Buffer) -> None:
            self.buffer = buffer
            super().__init__()

    class BufferSaved(Message):
        def __init__(self, buffer: Buffer) -> None:
            self.buffer = buffer
            super().__init__()

    class EditorStatus(Message):
        def __init__(self, text: str) -> None:
            self.text = text
            super().__init__()

    def __init__(self) -> None:
        super().__init__(id="editor-pane")
        self.buffers: list[Buffer] = []
        self.current_index = -1
        self._loading_buffer = False

    def compose(self) -> ComposeResult:
        yield EditorTabs(id="editor-tabs")
        yield Static("Open a file from the tree to begin editing.", id="empty-state")
        yield self._build_text_area()

    def _build_text_area(self) -> TextArea:
        try:
            editor = TextArea.code_editor("", id="editor")
        except Exception:
            editor = TextArea("", id="editor")
        for attr, value in (
            ("show_line_numbers", True),
            ("soft_wrap", False),
            ("indent_width", 4),
        ):
            try:
                setattr(editor, attr, value)
            except Exception:
                pass
        return editor

    @property
    def editor(self) -> TextArea:
        return self.query_one("#editor", TextArea)

    @property
    def tabs(self) -> EditorTabs:
        return self.query_one("#editor-tabs", EditorTabs)

    @property
    def empty_state(self) -> Static:
        return self.query_one("#empty-state", Static)

    def focus_editor(self) -> None:
        self.editor.focus()

    def insert_text(self, text: str) -> bool:
        buffer = self.current_buffer
        if buffer is None:
            return False
        self.editor.insert(text)
        self.focus_editor()
        return True

    def dirty_buffers(self) -> list[Buffer]:
        self._sync_from_editor()
        return [buffer for buffer in self.buffers if buffer.dirty]

    def has_dirty_buffers(self) -> bool:
        return any(buffer.dirty for buffer in self.dirty_buffers())

    def is_path_dirty(self, path: Path) -> bool:
        self._sync_from_editor()
        return any(buffer.path == path and buffer.dirty for buffer in self.buffers)

    def open_path(self, path: Path) -> None:
        for index, buffer in enumerate(self.buffers):
            if buffer.path == path:
                self._switch_to(index)
                return

        try:
            text = read_text_file(path)
        except ValueError as exc:
            self.post_message(self.EditorStatus(str(exc)))
            return

        buffer = Buffer(path=path, text=text, language=detect_language(path))
        self.buffers.append(buffer)
        self._switch_to(len(self.buffers) - 1)

    def save_current(self) -> None:
        buffer = self.current_buffer
        if buffer is None or buffer.path is None:
            self.post_message(self.EditorStatus("Nothing to save."))
            return

        self._sync_from_editor()
        write_text_file(buffer.path, buffer.text)
        buffer.dirty = False
        self.tabs.update_tabs(self.buffers, self.current_index)
        self.post_message(self.BufferSaved(buffer))
        self.post_message(self.EditorStatus(f"Saved {buffer.path.name}"))

    def save_path(self, path: Path) -> bool:
        self._sync_from_editor()
        for index, buffer in enumerate(self.buffers):
            if buffer.path != path:
                continue
            if buffer.path is None:
                return False
            write_text_file(buffer.path, buffer.text)
            buffer.dirty = False
            if index == self.current_index:
                self.tabs.update_tabs(self.buffers, self.current_index)
            else:
                self.tabs.update_tabs(self.buffers, self.current_index)
            self.post_message(self.BufferSaved(buffer))
            self.post_message(self.EditorStatus(f"Saved {buffer.path.name}"))
            return True
        return False

    def save_dirty_buffers(self) -> int:
        self._sync_from_editor()
        saved = 0
        for buffer in self.buffers:
            if not buffer.dirty or buffer.path is None:
                continue
            write_text_file(buffer.path, buffer.text)
            buffer.dirty = False
            saved += 1
            self.post_message(self.BufferSaved(buffer))
        self.tabs.update_tabs(self.buffers, self.current_index)
        if saved:
            self.post_message(self.EditorStatus(f"Saved {saved} file{'s' if saved != 1 else ''}."))
        return saved

    def close_current(self, force: bool = False) -> bool:
        if self.current_index < 0:
            return True
        buffer = self.current_buffer
        if buffer is None:
            return True
        if buffer.dirty and not force:
            self.post_message(self.EditorStatus(f"Unsaved changes in {buffer.name}; save or discard before closing."))
            return False

        self.buffers.pop(self.current_index)
        if not self.buffers:
            self.current_index = -1
            self._show_empty_state()
            self.post_message(self.EditorStatus(f"Closed {buffer.name}"))
            return True
        self.current_index = min(self.current_index, len(self.buffers) - 1)
        self._switch_to(self.current_index)
        self.post_message(self.EditorStatus(f"Closed {buffer.name}"))
        return True

    def close_path(self, path: Path, force: bool = False) -> bool:
        for index, buffer in enumerate(self.buffers):
            if buffer.path != path:
                continue
            if buffer.dirty and not force:
                self.post_message(self.EditorStatus(f"Unsaved changes in {buffer.name}; save or discard before deleting."))
                return False
            self.buffers.pop(index)
            if not self.buffers:
                self.current_index = -1
                self._show_empty_state()
                return True
            if index < self.current_index:
                self.current_index -= 1
            elif index == self.current_index:
                self.current_index = min(index, len(self.buffers) - 1)
                self._switch_to(self.current_index)
                return True
            self.tabs.update_tabs(self.buffers, self.current_index)
            return True
        return True

    def next_buffer(self) -> None:
        if len(self.buffers) < 2:
            return
        self._switch_to((self.current_index + 1) % len(self.buffers))

    def previous_buffer(self) -> None:
        if len(self.buffers) < 2:
            return
        self._switch_to((self.current_index - 1) % len(self.buffers))

    @property
    def current_buffer(self) -> Buffer | None:
        if self.current_index < 0 or self.current_index >= len(self.buffers):
            return None
        return self.buffers[self.current_index]

    def _switch_to(self, index: int) -> None:
        self._sync_from_editor()
        self.current_index = index
        buffer = self.buffers[index]
        self._loading_buffer = True
        self.empty_state.display = False
        self.editor.display = True
        try:
            self.editor.load_text(buffer.text)
        except Exception:
            self.editor.text = buffer.text
        try:
            self.editor.language = buffer.language
        except Exception:
            try:
                self.editor.language = None
            except Exception:
                pass
        try:
            self.editor.move_cursor(buffer.cursor_location)
        except Exception:
            pass
        self.tabs.update_tabs(self.buffers, self.current_index)
        self._loading_buffer = False
        self.post_message(self.BufferActivated(buffer))

    def _sync_from_editor(self) -> None:
        buffer = self.current_buffer
        if buffer is None or self._loading_buffer:
            return
        try:
            editor = self.editor
        except Exception:
            return
        try:
            buffer.text = editor.text
        except Exception:
            pass
        try:
            buffer.cursor_location = editor.cursor_location
        except Exception:
            pass

    def _show_empty_state(self) -> None:
        self.empty_state.display = True
        self.editor.display = False
        self.tabs.update_tabs([], -1)

    def on_mount(self) -> None:
        self._show_empty_state()

    def on_text_area_changed(self, _: TextArea.Changed) -> None:
        if self._loading_buffer:
            return
        buffer = self.current_buffer
        if buffer is None:
            return
        self._sync_from_editor()
        buffer.dirty = True
        self.tabs.update_tabs(self.buffers, self.current_index)
