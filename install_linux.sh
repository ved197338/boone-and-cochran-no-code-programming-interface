#!/usr/bin/env bash
set -euo pipefail

# Boone and Cochran — Linux Installer (supports sudo system-wide CLI & desktop install)
REPO_URL="https://github.com/ved197338/boone-and-cochran-no-code-programming-interface.git"
PREFIX_DIR="/opt/boone-cochran"

if [[ -f "./app.py" && -f "./cli.py" ]]; then
  SRC_DIR="$(pwd)"
else
  SRC_DIR="$PREFIX_DIR"
  if [[ "$EUID" -eq 0 ]]; then
    rm -rf "$SRC_DIR"
    git clone --depth 1 "$REPO_URL" "$SRC_DIR"
  else
    SRC_DIR="$HOME/.local/share/boone-cochran"
    rm -rf "$SRC_DIR"
    git clone --depth 1 "$REPO_URL" "$SRC_DIR"
  fi
fi

cd "$SRC_DIR"
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
.venv/bin/pip install --no-deps -e .

if [[ "$EUID" -eq 0 ]]; then
  ln -sf "$SRC_DIR/.venv/bin/boone-cochran" /usr/local/bin/boone-cochran
  cat >/usr/share/applications/boone-cochran.desktop <<EOF
[Desktop Entry]
Name=Boone and Cochran
Comment=No-Code Programming Interface
Exec=$SRC_DIR/.venv/bin/boone-cochran launch
Icon=$SRC_DIR/frontend/assets/icon.png
Type=Application
Terminal=false
Categories=Development;Electronics;
EOF
  echo "Installed system-wide! Run 'boone-cochran' from anywhere."
else
  mkdir -p "$HOME/.local/bin"
  ln -sf "$SRC_DIR/.venv/bin/boone-cochran" "$HOME/.local/bin/boone-cochran"
  echo "Installed! Run '$HOME/.local/bin/boone-cochran' (or re-run with sudo for /usr/local/bin)."
fi

