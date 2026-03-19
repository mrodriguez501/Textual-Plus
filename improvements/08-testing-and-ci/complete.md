# Testing And CI Complete

- Reorganized the test suite by layer under `tests/app`, `tests/services`, `tests/widgets`, and `tests/integration`.
- Added shared TUI test helpers so terminal interaction tests can reuse the same readiness and rendering waits.
- Expanded regression coverage for terminal restart failure paths and watcher-triggered tree refresh coalescing.
- Added repo-level `ruff` and `mypy` configuration plus a single `./scripts/check.sh` quality gate for local validation.
- Simplified `requirements-dev.txt` to install `.[dev]` from project metadata and added a GitHub Actions workflow that runs the quality gate on macOS and Linux across Python 3.11 and 3.12.
- Documented the development quality command in the README so local and CI validation use the same entry point.
