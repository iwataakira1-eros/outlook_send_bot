#!/usr/bin/env bash
# Build a standalone Linux executable for the Outlook Web Mail Bot.
#
# Run this ON A LINUX MACHINE (PyInstaller does not cross-compile from Windows).
# Output: dist/outlook-mail-bot
set -euo pipefail

cd "$(dirname "$0")"

# Tkinter is a system package, not a pip wheel. Make sure it is installed:
#   Debian/Ubuntu : sudo apt install python3-tk python3-venv
#   Fedora        : sudo dnf install python3-tkinter
#   Arch          : sudo pacman -S tk
if ! python3 -c 'import tkinter' 2>/dev/null; then
    echo "ERROR: Python 'tkinter' is missing. Install it first:" >&2
    echo "  Debian/Ubuntu: sudo apt install python3-tk" >&2
    echo "  Fedora:        sudo dnf install python3-tkinter" >&2
    echo "  Arch:          sudo pacman -S tk" >&2
    exit 1
fi

python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt pyinstaller

pyinstaller --clean --noconfirm mail_bot.spec

echo
echo "Done. Standalone binary: $(pwd)/dist/outlook-mail-bot"
echo "Distribute that single file. Recipients run it with: ./outlook-mail-bot"
