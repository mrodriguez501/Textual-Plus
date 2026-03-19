#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$ROOT_DIR/.venv"
BIN_DIR="${HOME}/.local/bin"
LAUNCHER_PATH="${BIN_DIR}/textual-plus"
TP_LAUNCHER_PATH="${BIN_DIR}/tp"
WHEEL_PATH=""

for candidate in "$ROOT_DIR"/textual_plus-*.whl; do
    if [[ -f "$candidate" ]]; then
        WHEEL_PATH="$candidate"
        break
    fi
done

install_package() {
    if [[ -n "$WHEEL_PATH" ]]; then
        "$VENV_DIR/bin/pip" install "$WHEEL_PATH"
        return
    fi

    "$VENV_DIR/bin/pip" install -e "$ROOT_DIR"
}

python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/python" -m pip install --upgrade pip
install_package

mkdir -p "$BIN_DIR"

cat >"$LAUNCHER_PATH" <<EOF
#!/usr/bin/env bash
set -euo pipefail
exec "$VENV_DIR/bin/textual-plus" "\$@"
EOF

cat >"$TP_LAUNCHER_PATH" <<EOF
#!/usr/bin/env bash
set -euo pipefail
exec "$VENV_DIR/bin/textual-plus" "\$@"
EOF

chmod +x "$LAUNCHER_PATH"
chmod +x "$TP_LAUNCHER_PATH"

printf '\nInstalled launcher: %s\n' "$LAUNCHER_PATH"
printf 'Installed shortcut: %s\n' "$TP_LAUNCHER_PATH"
if [[ -n "$WHEEL_PATH" ]]; then
    printf 'Installed package source: %s\n' "$WHEEL_PATH"
else
    printf 'Installed package source: editable checkout at %s\n' "$ROOT_DIR"
fi

if [[ ":${PATH}:" == *":${BIN_DIR}:"* ]]; then
    printf 'PATH already includes %s for this shell session.\n' "$BIN_DIR"
else
    printf 'Add %s to PATH in your shell profile to use the launchers globally.\n' "$BIN_DIR"
    printf 'Example:\n'
    printf '  export PATH="%s:$PATH"\n' "$BIN_DIR"
fi

printf '\nRun it from any directory with:\n'
printf 'textual-plus\n'
printf 'textual-plus /path/to/project\n'
printf 'tp\n'
printf 'tp /path/to/project\n'

printf '\nRun it without changing PATH:\n'
printf '%s/bin/textual-plus\n' "$VENV_DIR"
printf '%s/bin/textual-plus /path/to/project\n' "$VENV_DIR"

printf '\nExample for this repo:\n'
printf 'textual-plus %s\n' "$ROOT_DIR"
