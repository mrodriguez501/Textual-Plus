from textual.geometry import Size

from textual_plus.widgets.terminal import compute_terminal_dimensions


def test_terminal_dimensions_fall_back_to_inner_box_size() -> None:
    columns, rows = compute_terminal_dimensions(Size(80, 12))

    assert (columns, rows) == (78, 10)


def test_terminal_dimensions_prefer_content_size_when_available() -> None:
    columns, rows = compute_terminal_dimensions(Size(80, 12), Size(60, 8))

    assert (columns, rows) == (60, 8)
