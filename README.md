# Outlook Web Mail Bot

A small desktop tool that sends a batch of emails through **Outlook on the Web**
(outlook.office.com / outlook.com) by driving the keyboard. It reads recipients,
subjects, and bodies from an `.xlsx` spreadsheet and composes/sends each one.

Works on Linux, Windows, and macOS. This README focuses on building and
distributing the **Linux** standalone binary.

---

## Spreadsheet format

The first row must be a header containing these columns (any order, extra
columns are ignored):

| email            | subject        | body                  |
|------------------|----------------|-----------------------|
| jane@example.com | Hello          | Hi Jane, ...          |
| bob@example.com  | Quick question | Hey Bob, ...          |

A `sample.xlsx` is included.

---

## For end users (running the binary)

1. Make it executable and run it:
   ```bash
   chmod +x outlook-mail-bot
   ./outlook-mail-bot
   ```
2. **Select XLSX...** and pick your spreadsheet.
3. Open Outlook on the Web in your browser and **click into the message list**.
4. Press **Alt+S** (or the Start button) and release the Alt key. After a short
   countdown the bot starts composing and sending.
5. **Alt+E** stops. Pressing **Start** again **resumes from the round it stopped
   on**. **Restart** starts over from the first row.

### Navigation settings (in the window)

The bot navigates the compose form with the keyboard, so a few values can be
tuned for your Outlook layout/language:

- **New-mail key** — Outlook Web shortcut to open a new message. Default `n`.
- **Send key** — shortcut to send. Default `ctrl+enter`.
- **Tabs To→Subject** — Tab presses from the recipient field to Subject. Default `1`.
- **Tabs Subject→Body** — Tab presses from Subject to the body. Default `1`.

> Hotkey syntax: combine with `+`, e.g. `ctrl+enter`, `alt+n`, `n`.

### Important Outlook Web prerequisites

- In Outlook Web, **Settings → General → Keyboard shortcuts**, confirm shortcuts
  are enabled (the `n` = new message shortcut comes from the Outlook scheme).
- Make sure **Ctrl+Enter to send** is enabled (Outlook Web sometimes prompts the
  first time). If your Outlook doesn't support Ctrl+Enter, change the **Send key**
  to whatever your setup uses, or set it to a Tab-count + `enter` flow.
- Tune the Tab counts to your form: if the recipient field is followed by Cc/Bcc
  before Subject, you may need `2` instead of `1`.

---

## ⚠️ X11 vs Wayland (read this)

This tool synthesizes keystrokes via `pynput`, which on Linux uses the **X11**
(XTEST) backend.

- **X11 sessions: works.**
- **Wayland sessions (default on recent Ubuntu/Fedora/GNOME): synthetic
  keystrokes are blocked by the compositor and the bot will not type.**

To check your session: `echo $XDG_SESSION_TYPE` (prints `x11` or `wayland`).

If it says `wayland`, log out and pick **"GNOME on Xorg"** (or your DE's Xorg
session) at the login screen, then run the bot. (A Wayland-native build would
require `ydotool` + a uinput daemon; ask if you need that variant.)

---

## For the distributor (building the binary)

The Linux equivalent of a Windows `.exe` is a single PyInstaller executable:
`dist/outlook-mail-bot`. Ship that one file — recipients don't need Python
installed.

**PyInstaller cannot cross-compile.** A Linux binary can only be produced on
Linux. Pick whichever applies:

### Option A — Build from Windows using Docker (recommended)

No Linux machine needed. Requires **Docker Desktop** running.

```powershell
./build_in_docker.ps1
```

(Linux/macOS hosts: `./build_in_docker.sh`.) This spins up an Ubuntu container,
builds inside it, and copies `dist/outlook-mail-bot` back to your folder.

> The binary is built on Ubuntu 22.04, so it runs on Ubuntu 22.04+ (glibc ≥ 2.35).
> For older targets like Ubuntu 20.04, change the base tag in `Dockerfile.build`
> to `20.04` and rebuild.

### Option B — Build natively on an Ubuntu machine

```bash
# 1. System prerequisite: Tkinter (not a pip package)
sudo apt install python3-tk python3-venv      # Debian/Ubuntu
# sudo dnf install python3-tkinter            # Fedora
# sudo pacman -S tk                           # Arch

# 2. Build
./build_linux.sh
```

Both options produce the same single self-contained executable
`dist/outlook-mail-bot`. (Tkinter is bundled into the binary; the system
`python3-tk` is only needed at build time.)

### Manual native build (equivalent to build_linux.sh)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt pyinstaller
pyinstaller --clean --noconfirm mail_bot.spec
```

---

## Running from source (no build)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 mail_bot.py
```

---

## Files

| File               | Purpose                                          |
|--------------------|--------------------------------------------------|
| `mail_bot.py`      | The application                                  |
| `requirements.txt` | Python dependencies (`openpyxl`, `pynput`)       |
| `mail_bot.spec`    | PyInstaller build recipe                          |
| `build_linux.sh`   | One-command Linux build script                   |
| `sample.xlsx`      | Example spreadsheet                              |
