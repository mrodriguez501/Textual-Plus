from pathlib import Path

import pytest

from textual_plus.services.files import delete_file, read_text_file, write_text_file


def test_write_and_read_round_trip(tmp_path: Path) -> None:
    sample = tmp_path / "sample.py"
    write_text_file(sample, "print('hello')\n")
    assert read_text_file(sample) == "print('hello')\n"


def test_delete_file_removes_existing_file(tmp_path: Path) -> None:
    sample = tmp_path / "sample.py"
    write_text_file(sample, "print('hello')\n")

    delete_file(sample)

    assert not sample.exists()


def test_delete_file_rejects_directories(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="is not a file"):
        delete_file(tmp_path)
