#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST_DIR="$ROOT_DIR/dist"
RELEASE_DIR="$ROOT_DIR/release/textual-plus"

cd "$ROOT_DIR"

if ! python3 -m build --version >/dev/null 2>&1; then
    printf 'python -m build is required. Install the dev toolchain first:\n' >&2
    printf '  python3 -m pip install -e \".[dev]\"\n' >&2
    exit 1
fi

rm -rf "$DIST_DIR"
python3 -m build --sdist --wheel --no-isolation "$ROOT_DIR"

rm -rf "$RELEASE_DIR"
mkdir -p "$RELEASE_DIR"

cp "$DIST_DIR"/textual_plus-*.whl "$RELEASE_DIR"/
cp "$DIST_DIR"/textual_plus-*.tar.gz "$RELEASE_DIR"/
cp "$ROOT_DIR/README.md" "$RELEASE_DIR"/
cp "$ROOT_DIR/CHANGELOG.md" "$RELEASE_DIR"/
cp "$ROOT_DIR/RELEASING.md" "$RELEASE_DIR"/
cp "$ROOT_DIR/LICENSE" "$RELEASE_DIR"/

printf 'Release bundle created at %s\n' "$RELEASE_DIR"
printf 'Share that folder, or zip it with:\n'
printf '  cd %s && zip -r textual-plus-release.zip textual-plus\n' "$(dirname "$RELEASE_DIR")"
