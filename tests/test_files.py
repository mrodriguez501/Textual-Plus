from pathlib import Path

from textual_plus.services.files import read_text_file, write_text_file


def test_write_and_read_round_trip(tmp_path: Path) -> None:
    sample = tmp_path / "sample.py"
    write_text_file(sample, "print('hello')\n")
    assert read_text_file(sample) == "print('hello')\n"
