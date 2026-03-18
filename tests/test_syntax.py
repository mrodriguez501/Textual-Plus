from pathlib import Path

from textual_plus.services.syntax import detect_language


def test_detects_python() -> None:
    assert detect_language(Path("app.py")) == "python"


def test_detects_tsx() -> None:
    assert detect_language(Path("App.tsx")) == "tsx"


def test_detects_php() -> None:
    assert detect_language(Path("index.php")) == "php"
