# Releasing Textual Plus

## Supported Matrix

- Python: 3.11 and 3.12
- Operating systems: macOS and Linux
- Shells: `bash`, `zsh`, and compatible POSIX shells exposed through `$SHELL`

## Versioning Policy

- Follow Semantic Versioning.
- Cut patch releases for fixes and packaging-only updates.
- Cut minor releases for backward-compatible features and UX additions.
- Cut major releases for intentional breaking changes to runtime behavior or public packaging expectations.

## Release Checklist

1. Ensure the worktree is clean.
2. Run `python3 -m pip install -e ".[dev]"`.
3. Run `./scripts/check.sh`.
4. Review `CHANGELOG.md` and move the relevant items out of `Unreleased`.
5. Update `pyproject.toml` and `textual_plus/__init__.py` to the release version.
6. Commit the release metadata changes.
7. Run `./scripts/package_release.sh`.
8. Verify that `dist/` contains one wheel and one source tarball for the target version.
9. Verify that `release/textual-plus/` contains the wheel, sdist, `README.md`, `CHANGELOG.md`, `RELEASING.md`, and `LICENSE`.

## Reproducible Build Notes

- `scripts/package_release.sh` expects the `.[dev]` toolchain to already be installed and builds from that prepared environment with `--no-isolation`.
- The release bundle is assembled only from the generated wheel, source tarball, and checked-in documentation files.
- If you need to rebuild, delete `dist/` and rerun the script from a clean checkout or a clean virtual environment.
