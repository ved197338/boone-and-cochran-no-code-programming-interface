#!/usr/bin/env bash
set -euo pipefail

# Boone and Cochran — Linux Installer (Clean Upgrade + Optional Qwen GGUF Model)
REPO_URL="https://github.com/ved197338/boone-and-cochran-no-code-programming-interface.git"
MODEL_URL="https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF/resolve/main/qwen2.5-coder-3b-instruct-q4_k_m.gguf"

echo "[1/4] Removing older installations..."
rm -rf "$HOME/.local/share/boone-cochran" "$HOME/.local/bin/boone-cochran"
if [[ "$EUID" -eq 0 ]]; then
  rm -rf /opt/boone-cochran /usr/local/bin/boone-cochran /usr/share/applications/boone-cochran.desktop
  SRC_DIR="/opt/boone-cochran"
else
  SRC_DIR="$HOME/.local/share/boone-cochran"
fi

echo "[2/4] Downloading latest release..."
git clone --depth 1 "$REPO_URL" "$SRC_DIR"
cd "$SRC_DIR"

echo "[3/4] Setting up virtual environment and CLI..."
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
.venv/bin/pip install --no-deps -e .
.venv/bin/pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu >/dev/null 2>&1 || true

if [[ "${SKIP_MODEL_DOWNLOAD:-0}" != "1" ]]; then
  echo "[4/4] Downloading Qwen2.5-Coder-3B-Instruct (Q4_K_M GGUF) model..."
  mkdir -p "$SRC_DIR/models"
  curl -fL --progress-bar "$MODEL_URL" -o "$SRC_DIR/models/qwen2.5-coder-3b-instruct-q4_k_m.gguf"
fi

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
