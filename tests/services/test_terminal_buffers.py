from textual_plus.services.terminal_buffers import TerminalBuffer


class DummySession:
    pass


def test_terminal_buffer_display_name_for_running_terminal() -> None:
    buffer = TerminalBuffer(name="term 1", session=DummySession())  # type: ignore[arg-type]

    assert buffer.display_name == "term 1"


def test_terminal_buffer_display_name_marks_exited_terminal() -> None:
    buffer = TerminalBuffer(name="term 2", session=DummySession(), exited_code=0)  # type: ignore[arg-type]

    assert buffer.display_name == "term 2*"
