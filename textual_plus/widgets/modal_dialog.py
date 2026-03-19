from __future__ import annotations

from textual.containers import Container
from textual.widgets import Static


MODAL_CSS = """
Screen {
    layers: base overlay;
}

.modal-backdrop {
    align: center middle;
    background: rgba(5, 10, 14, 0.72);
    layer: overlay;
}

.modal-dialog {
    width: 72;
    height: auto;
    max-height: 85%;
    padding: 1;
    border: solid #4f6b88;
    background: #101822;
    color: #d7e0ea;
}

.modal-title {
    padding: 0 0 1 0;
    text-style: bold;
    color: #f3f7fb;
}

.modal-message {
    padding: 0 0 1 0;
    color: #9eb2c7;
}
"""


def dialog_container(*children, width: int | None = None, dialog_id: str | None = None) -> Container:
    container = Container(*children, id=dialog_id, classes="modal-dialog")
    if width is not None:
        container.styles.width = width
    return container


def dialog_title(text: str, title_id: str | None = None) -> Static:
    return Static(text, id=title_id, classes="modal-title")


def dialog_message(text: str, message_id: str | None = None) -> Static:
    return Static(text, id=message_id, classes="modal-message")
