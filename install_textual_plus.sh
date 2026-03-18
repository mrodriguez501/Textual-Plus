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

detect_shell_profile() {
    if [[ -n "${ZSH_VERSION:-}" ]] || [[ "${SHELL:-}" == */zsh ]]; then
        printf '%s\n' "${HOME}/.zshrc"
        return
    fi

    if [[ -n "${BASH_VERSION:-}" ]] || [[ "${SHELL:-}" == */bash ]]; then
        if [[ -f "${HOME}/.bash_profile" ]]; then
            printf '%s\n' "${HOME}/.bash_profile"
        else
            printf '%s\n' "${HOME}/.bashrc"
        fi
        return
    fi

    printf '%s\n' "${HOME}/.profile"
}

ensure_line_in_file() {
    local line="$1"
    local file_path="$2"

    mkdir -p "$(dirname "$file_path")"
    touch "$file_path"

    if ! grep -Fqx "$line" "$file_path"; then
        printf '\n%s\n' "$line" >>"$file_path"
    fi
}

install_package() {
    if [[ -n "$WHEEL_PATH" ]]; then
        "$VENV_DIR/bin/pip" install "$WHEEL_PATH"
        return
    fi

    "$VENV_DIR/bin/pip" install -r "$ROOT_DIR/requirements.txt"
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

PROFILE_PATH="$(detect_shell_profile)"

ensure_line_in_file "export PATH=\"$BIN_DIR:\$PATH\"" "$PROFILE_PATH"
ensure_line_in_file "alias tp=\"textual-plus\"" "$PROFILE_PATH"

printf '\nInstalled launcher: %s\n' "$LAUNCHER_PATH"
printf 'Installed shortcut: %s\n' "$TP_LAUNCHER_PATH"
printf 'Updated shell profile: %s\n' "$PROFILE_PATH"
if [[ -n "$WHEEL_PATH" ]]; then
    printf 'Installed package source: %s\n' "$WHEEL_PATH"
else
    printf 'Installed package source: editable checkout at %s\n' "$ROOT_DIR"
fi

if [[ ":${PATH}:" == *":${BIN_DIR}:"* ]]; then
    printf 'PATH already includes %s for this shell session.\n' "$BIN_DIR"
else
    printf 'PATH will be available after reloading your shell.\n'
fi

printf 'Reload your shell with:\n'
printf 'source %s\n' "$PROFILE_PATH"

printf '\nRun it from any directory with:\n'
printf 'textual-plus\n'
printf 'textual-plus /path/to/project\n'
printf 'tp\n'
printf 'tp /path/to/project\n'

printf '\nExample for this repo:\n'
printf 'textual-plus %s\n' "$ROOT_DIR"
