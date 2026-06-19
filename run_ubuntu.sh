#!/usr/bin/env bash
# One-shot launcher for the Outlook Web Mail Bot on Ubuntu.
#
#   bash run_ubuntu.sh
#
# It installs prerequisites, sets up a local virtualenv, and starts the app.
set -euo pipefail

cd "$(dirname "$0")"

echo "== Outlook Web Mail Bot - Ubuntu launcher =="

# --- 1. Warn about Wayland (synthetic keystrokes only work on X11) ----------
if [ "${XDG_SESSION_TYPE:-}" = "wayland" ]; then
    echo
    echo "WARNING: You are on a Wayland session. This bot types via X11 and will"
    echo "         NOT send keystrokes under Wayland."
    echo "         Log out, click the gear at the login screen, choose"
    echo "         'Ubuntu on Xorg', log back in, then run this again."
    echo
    read -r -p "Continue anyway? [y/N] " ans
    case "$ans" in
        y|Y) ;;
        *) echo "Aborted."; exit 1 ;;
    esac
fi

# --- 2. System prerequisite: Tkinter (not a pip package) --------------------
if ! python3 -c 'import tkinter' >/dev/null 2>&1; then
    echo "Installing system packages (python3-tk, venv, pip)... [sudo]"
    sudo apt update
    sudo apt install -y python3-tk python3-venv python3-pip
fi

# --- 3. Virtualenv + Python dependencies ------------------------------------
if [ ! -d .venv ]; then
    echo "Creating virtualenv (.venv)..."
    python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

# Install deps only if missing, so re-runs start instantly.
if ! python3 -c 'import openpyxl, pynput' >/dev/null 2>&1; then
    echo "Installing Python dependencies..."
    pip install --upgrade pip
    pip install -r requirements.txt
fi

# --- 4. Launch --------------------------------------------------------------
echo "Starting Mail Bot..."
exec python3 mail_bot.py
