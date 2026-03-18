#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST_DIR="$ROOT_DIR/dist"
RELEASE_DIR="$ROOT_DIR/release/textual-plus"

cd "$ROOT_DIR"

python3 -m pip install --upgrade build
python3 -m build --sdist --wheel

rm -rf "$RELEASE_DIR"
mkdir -p "$RELEASE_DIR"

cp "$DIST_DIR"/textual_plus-*.whl "$RELEASE_DIR"/
cp "$DIST_DIR"/textual_plus-*.tar.gz "$RELEASE_DIR"/
cp "$ROOT_DIR/install_textual_plus.sh" "$RELEASE_DIR"/

printf 'Release bundle created at %s\n' "$RELEASE_DIR"
printf 'Share that folder, or zip it with:\n'
printf '  cd %s && zip -r textual-plus-release.zip textual-plus\n' "$(dirname "$RELEASE_DIR")"
