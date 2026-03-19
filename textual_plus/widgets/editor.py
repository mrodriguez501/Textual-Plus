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
    EMPTY_STATE_TEXT = (
        "Open a file from the tree or press Ctrl+Shift+O to jump to a file.\n"
        "Press Ctrl+K for commands, Ctrl+F to search the active file, and Ctrl+Shift+F to search the workspace."
    )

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
        yield Static(self.EMPTY_STATE_TEXT, id="empty-state")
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

    @property
    def current_path(self) -> Path | None:
        buffer = self.current_buffer
        return None if buffer is None else buffer.path

    @property
    def current_text(self) -> str:
        self._sync_from_editor()
        buffer = self.current_buffer
        return "" if buffer is None else buffer.text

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

    def new_file(self, path: Path | None = None, text: str = "") -> Buffer:
        language = None if path is None else detect_language(path)
        buffer = Buffer(path=path, text=text, language=language)
        self.buffers.append(buffer)
        self._switch_to(len(self.buffers) - 1)
        self.post_message(self.EditorStatus(f"Opened new buffer: {buffer.name}"))
        return buffer

    def open_path(self, path: Path) -> None:
        for index, buffer in enumerate(self.buffers):
            if buffer.path == path:
                buffer.refresh_disk_state()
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
        if buffer is None:
            self.post_message(self.EditorStatus("Nothing to save."))
            return

        self._sync_from_editor()
        if buffer.path is None:
            self.post_message(self.EditorStatus("Untitled buffer; use Save As to choose a path."))
            return
        error = self._save_blocker_message(buffer)
        if error is not None:
            self.post_message(self.EditorStatus(error))
            self.tabs.update_tabs(self.buffers, self.current_index)
            return
        write_text_file(buffer.path, buffer.text)
        buffer.mark_saved()
        self.tabs.update_tabs(self.buffers, self.current_index)
        self.post_message(self.BufferSaved(buffer))
        self.post_message(self.EditorStatus(f"Saved {buffer.path.name}"))

    def save_current_as(self, path: Path) -> bool:
        buffer = self.current_buffer
        if buffer is None:
            self.post_message(self.EditorStatus("Nothing to save."))
            return False

        self._sync_from_editor()
        current_path = buffer.path
        target_name = path.name or str(path)
        if path.exists() and path.is_dir():
            self.post_message(self.EditorStatus(f"{target_name} is a folder; choose a file path instead."))
            return False
        if not path.parent.exists():
            self.post_message(self.EditorStatus(f"Parent folder does not exist: {path.parent}"))
            return False
        if not path.parent.is_dir():
            self.post_message(self.EditorStatus(f"Parent path is not a folder: {path.parent}"))
            return False
        if path.exists() and current_path != path:
            self.post_message(self.EditorStatus(f"{target_name} already exists; choose a different file name."))
            return False
        write_text_file(path, buffer.text)
        buffer.language = detect_language(path)
        buffer.mark_saved(path)
        self.tabs.update_tabs(self.buffers, self.current_index)
        self.post_message(self.BufferSaved(buffer))
        self.post_message(self.EditorStatus(f"Saved as {target_name}"))
        return True

    def save_path(self, path: Path) -> bool:
        self._sync_from_editor()
        for index, buffer in enumerate(self.buffers):
            if buffer.path != path:
                continue
            if buffer.path is None:
                self.post_message(self.EditorStatus("Untitled buffer; use Save As to choose a path."))
                return False
            error = self._save_blocker_message(buffer)
            if error is not None:
                self.post_message(self.EditorStatus(error))
                self.tabs.update_tabs(self.buffers, self.current_index)
                return False
            write_text_file(buffer.path, buffer.text)
            buffer.mark_saved()
            self.tabs.update_tabs(self.buffers, self.current_index)
            self.post_message(self.BufferSaved(buffer))
            self.post_message(self.EditorStatus(f"Saved {buffer.path.name}"))
            return True
        return False

    def save_dirty_buffers(self) -> int:
        self._sync_from_editor()
        saved = 0
        skipped = 0
        for buffer in self.buffers:
            if not buffer.dirty:
                continue
            if buffer.path is None or self._save_blocker_message(buffer) is not None:
                skipped += 1
                continue
            write_text_file(buffer.path, buffer.text)
            buffer.mark_saved()
            saved += 1
            self.post_message(self.BufferSaved(buffer))
        self.tabs.update_tabs(self.buffers, self.current_index)
        if saved:
            self.post_message(self.EditorStatus(f"Saved {saved} file{'s' if saved != 1 else ''}."))
        elif skipped:
            self.post_message(self.EditorStatus("No dirty buffers were safe to save."))
        return saved

    def revert_current(self) -> bool:
        buffer = self.current_buffer
        if buffer is None:
            self.post_message(self.EditorStatus("Nothing to revert."))
            return False
        if buffer.path is None:
            buffer.text = buffer.saved_text
            buffer.dirty = False
            buffer.externally_changed = False
            self._switch_to(self.current_index)
            self.post_message(self.EditorStatus("Reverted untitled buffer."))
            return True
        if not buffer.path.exists():
            buffer.refresh_disk_state()
            self.tabs.update_tabs(self.buffers, self.current_index)
            self.post_message(self.EditorStatus(f"{buffer.path.name} is missing on disk; cannot revert."))
            return False
        try:
            text = read_text_file(buffer.path)
        except ValueError as exc:
            self.post_message(self.EditorStatus(str(exc)))
            return False
        buffer.text = text
        buffer.language = detect_language(buffer.path)
        buffer.mark_saved()
        self._switch_to(self.current_index)
        self.post_message(self.EditorStatus(f"Reloaded {buffer.path.name} from disk."))
        return True

    def refresh_open_buffers(self) -> None:
        for buffer in self.buffers:
            buffer.refresh_disk_state()
        self.tabs.update_tabs(self.buffers, self.current_index)

    def reset_workspace(self) -> None:
        self.buffers.clear()
        self.current_index = -1
        self._loading_buffer = False
        try:
            self.editor.load_text("")
        except Exception:
            self.editor.text = ""
        self._show_empty_state()

    def close_current(self, force: bool = False) -> bool:
        if self.current_index < 0:
            return True
        self._sync_from_editor()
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
        self._sync_from_editor()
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

    def open_paths_under(self, root: Path) -> list[Path]:
        paths: list[Path] = []
        for buffer in self.buffers:
            if buffer.path is None:
                continue
            if buffer.path == root:
                paths.append(buffer.path)
                continue
            try:
                buffer.path.relative_to(root)
            except ValueError:
                continue
            paths.append(buffer.path)
        return paths

    def dirty_paths_under(self, root: Path) -> list[Path]:
        self._sync_from_editor()
        dirty_paths: list[Path] = []
        for buffer in self.buffers:
            if buffer.path is None or not buffer.dirty:
                continue
            if buffer.path == root:
                dirty_paths.append(buffer.path)
                continue
            try:
                buffer.path.relative_to(root)
            except ValueError:
                continue
            dirty_paths.append(buffer.path)
        return dirty_paths

    def save_paths(self, paths: list[Path]) -> bool:
        for path in paths:
            if not self.save_path(path):
                return False
        return True

    def close_paths_under(self, root: Path, force: bool = False) -> bool:
        self._sync_from_editor()
        targets = set(self.open_paths_under(root))
        if not targets:
            return True
        original_current_path = None if self.current_buffer is None else self.current_buffer.path
        retained_buffers = [buffer for buffer in self.buffers if buffer.path not in targets]
        removed_current = original_current_path in targets
        self.buffers = retained_buffers
        if not self.buffers:
            self.current_index = -1
            self._show_empty_state()
            return True
        if removed_current:
            self.current_index = min(self.current_index, len(self.buffers) - 1)
            self._switch_to(self.current_index)
            return True
        if original_current_path is not None:
            for index, buffer in enumerate(self.buffers):
                if buffer.path == original_current_path:
                    self.current_index = index
                    self.tabs.update_tabs(self.buffers, self.current_index)
                    return True
        self.current_index = min(self.current_index, len(self.buffers) - 1)
        self.tabs.update_tabs(self.buffers, self.current_index)
        return True

    def remap_path(self, old_path: Path, new_path: Path) -> None:
        changed = False
        for buffer in self.buffers:
            if buffer.path is None:
                continue
            mapped_path: Path | None = None
            if buffer.path == old_path:
                mapped_path = new_path
            else:
                try:
                    relative = buffer.path.relative_to(old_path)
                except ValueError:
                    relative = None
                if relative is not None:
                    mapped_path = new_path / relative
            if mapped_path is None:
                continue
            buffer.path = mapped_path
            buffer.language = detect_language(mapped_path)
            buffer.capture_disk_state()
            changed = True
        if changed:
            self.tabs.update_tabs(self.buffers, self.current_index)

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

    def move_cursor_to(self, line_number: int, column: int = 1) -> bool:
        if self.current_buffer is None:
            return False
        line_index = max(line_number - 1, 0)
        column_index = max(column - 1, 0)
        self.editor.move_cursor((line_index, column_index), center=True)
        self.focus_editor()
        return True

    def _switch_to(self, index: int) -> None:
        self._sync_from_editor()
        self.current_index = index
        buffer = self.buffers[index]
        buffer.refresh_disk_state()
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
        buffer.dirty = buffer.text != buffer.saved_text

    def _show_empty_state(self) -> None:
        self.empty_state.display = True
        self.editor.display = False
        self.empty_state.update(self.EMPTY_STATE_TEXT)
        self.tabs.update_tabs([], -1)

    def on_mount(self) -> None:
        self._show_empty_state()

    def on_text_area_changed(self, _: TextArea.Changed) -> None:
        if self._loading_buffer:
            return
        buffer = self.current_buffer
        if buffer is None:
            return
        previous_display_name = buffer.display_name
        self._sync_from_editor()
        buffer.refresh_disk_state()
        if buffer.display_name != previous_display_name:
            self.tabs.update_tabs(self.buffers, self.current_index)

    def _save_blocker_message(self, buffer: Buffer) -> str | None:
        buffer.refresh_disk_state()
        if buffer.path is None:
            return "Untitled buffer; use Save As to choose a path."
        if buffer.read_only:
            return f"{buffer.path.name} is read-only; use Save As to write elsewhere."
        if buffer.missing_on_disk:
            return f"{buffer.path.name} is missing on disk; revert or Save As before saving."
        if buffer.externally_changed:
            return f"{buffer.path.name} changed on disk; revert or Save As before saving."
        return None
