#!/usr/bin/env bash
set -euo pipefail

python -m pytest
python -m ruff check .
python -m mypy textual_plus/services/workspace.py textual_plus/widgets/editor.py
