#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$ROOT_DIR/.venv"
BIN_DIR="${HOME}/.local/bin"
LAUNCHER_PATH="${BIN_DIR}/textual-plus"

python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/python" -m pip install --upgrade pip
"$VENV_DIR/bin/pip" install -r "$ROOT_DIR/requirements.txt"
"$VENV_DIR/bin/pip" install -e "$ROOT_DIR"

mkdir -p "$BIN_DIR"

cat >"$LAUNCHER_PATH" <<EOF
#!/usr/bin/env bash
set -euo pipefail
exec "$VENV_DIR/bin/textual-plus" "\$@"
EOF

chmod +x "$LAUNCHER_PATH"

printf '\nInstalled launcher: %s\n' "$LAUNCHER_PATH"

case ":${PATH}:" in
    *":${BIN_DIR}:"*)
        printf 'Your PATH already includes %s\n' "$BIN_DIR"
        ;;
    *)
        printf 'Add this to your shell profile to run textual-plus directly:\n'
        printf 'export PATH="%s:$PATH"\n' "$BIN_DIR"
        ;;
esac

printf '\nRun it with:\n'
printf 'textual-plus %s\n' "$ROOT_DIR"
