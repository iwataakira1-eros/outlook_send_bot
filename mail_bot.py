import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import uiautomation as auto
from openpyxl import load_workbook
from pynput import keyboard
from pynput.keyboard import Controller, Key

KEY_DELAY = 0.2
ROUND_DELAY = 0.1
START_DELAY = 0.1
COMPOSE_TARGET = "new email"
COMPOSE_ANOTHER_TAEGET = "new mail"
SEND_TARGET = "Send"
SUBJECT_TARGET = "subject"
MAX_TABS_TO_COMPOSE = 100
MAX_TABS_TO_SEND = 100
MAX_TABS_TO_SUBJECT = 20
REQUIRED_COLUMNS = ("email", "subject", "body")
EDITABLE_TYPES = ("EditControl", "DocumentControl", "ComboBoxControl")
FIELD_SETTLE_TIMEOUT = 5.0
FIELD_POLL = 0.1


class MailBot:
    def __init__(self):
        self.rows = []
        self.kb = Controller()
        self.worker = None
        self.stop_event = threading.Event()
        self.next_round = 1

        self.root = tk.Tk()
        self.root.title("Mail Bot")
        self.root.geometry("460x280")
        self.root.resizable(False, False)

        frm = ttk.Frame(self.root, padding=14)
        frm.pack(fill="both", expand=True)

        ttk.Button(frm, text="Select XLSX...", command=self.pick_xlsx).grid(row=0, column=0, sticky="w")
        self.file_label = ttk.Label(frm, text="No file selected", foreground="#666")
        self.file_label.grid(row=0, column=1, padx=(10, 0), sticky="w")

        ttk.Label(frm, text="MAX_NUM:").grid(row=1, column=0, sticky="w", pady=(12, 0))
        self.max_num_var = tk.StringVar(value="20")
        ttk.Spinbox(
            frm, from_=1, to=100000, width=8, textvariable=self.max_num_var
        ).grid(row=1, column=1, padx=(10, 0), sticky="w", pady=(12, 0))

        ttk.Label(
            frm,
            text="Hotkeys:  Alt+S = start    Alt+E = stop",
            foreground="#444",
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(14, 0))

        ttk.Label(
            frm,
            text="Focus the target window BEFORE pressing Alt+S.",
            foreground="#888",
        ).grid(row=3, column=0, columnspan=2, sticky="w")

        self.status_var = tk.StringVar(value="Idle")
        ttk.Label(frm, textvariable=self.status_var, foreground="#0a7").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(14, 0)
        )

        btn_frame = ttk.Frame(frm)
        btn_frame.grid(row=5, column=0, columnspan=2, sticky="w", pady=(14, 0))
        ttk.Button(btn_frame, text="Start  (Alt+S)", command=self.start).pack(side="left")
        ttk.Button(btn_frame, text="Stop  (Alt+E)", command=self.stop).pack(side="left", padx=(10, 0))
        ttk.Button(btn_frame, text="Restart", command=self.restart).pack(side="left", padx=(10, 0))

        self.hotkeys = keyboard.GlobalHotKeys(
            {"<alt>+s": self.start, "<alt>+e": self.stop}
        )
        self.hotkeys.start()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def pick_xlsx(self):
        path = filedialog.askopenfilename(
            title="Select XLSX",
            filetypes=[("Excel files", "*.xlsx *.xlsm"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            wb = load_workbook(path, read_only=True, data_only=True)
            ws = wb.active
            row_iter = ws.iter_rows(values_only=True)
            try:
                header_row = next(row_iter)
            except StopIteration:
                header_row = ()
            header = [str(c).strip() if c is not None else "" for c in header_row]
            rows = []
            for raw in row_iter:
                if not raw or all(c is None or str(c).strip() == "" for c in raw):
                    continue
                row = {}
                for i, name in enumerate(header):
                    if not name:
                        continue
                    value = raw[i] if i < len(raw) else None
                    row[name] = "" if value is None else str(value)
                rows.append(row)
            wb.close()
        except Exception as e:
            messagebox.showerror("XLSX error", str(e))
            return

        if not rows:
            messagebox.showerror("XLSX error", "Sheet has no data rows.")
            return
        missing = [c for c in REQUIRED_COLUMNS if c not in header]
        if missing:
            messagebox.showerror(
                "XLSX error",
                f"Missing required column(s): {', '.join(missing)}.\n"
                f"Expected header columns: {', '.join(REQUIRED_COLUMNS)}.",
            )
            return

        self.rows = rows
        self.next_round = 1
        self.file_label.config(text=f"{Path(path).name}  ({len(rows)} rows)")

    def set_status(self, text):
        self.root.after(0, lambda: self.status_var.set(text))

    def start(self):
        if self.worker and self.worker.is_alive():
            return
        if not self.rows:
            messagebox.showwarning("No file", "Select an XLSX file first.")
            return

        try:
            max_num = int(self.max_num_var.get())
        except (TypeError, ValueError):
            max_num = 0
        if max_num < 1:
            max_num = 0  # 0 disables the periodic Alt+F4

        n = len(self.rows)
        self.stop_event.clear()
        self.worker = threading.Thread(target=self.run_bot, args=(n, max_num), daemon=True)
        self.worker.start()

    def stop(self):
        if self.worker and self.worker.is_alive():
            self.stop_event.set()
            self.set_status("Stopping...")

    def restart(self):
        threading.Thread(target=self._restart, daemon=True).start()

    def _restart(self):
        if self.worker and self.worker.is_alive():
            self.stop_event.set()
            self.set_status("Restarting...")
            self.worker.join(timeout=5.0)
        # Restart means start over from the first round, not resume.
        self.next_round = 1
        self.root.after(0, self.start)

    def tap(self, key):
        self.kb.press(key)
        self.kb.release(key)
        time.sleep(KEY_DELAY)

    def tap_alt_f4(self):
        self.kb.press(Key.alt)
        self.kb.press(Key.f4)
        self.kb.release(Key.f4)
        self.kb.release(Key.alt)
        time.sleep(KEY_DELAY)

    def tap_n(self, key, n):
        for _ in range(n):
            if self.stop_event.is_set():
                return False
            self.tap(key)
        return True

    def tap_shift_tab(self):
        self.kb.press(Key.shift)
        self.kb.press(Key.tab)
        self.kb.release(Key.tab)
        self.kb.release(Key.shift)
        time.sleep(KEY_DELAY)

    def focused_name(self):
        try:
            el = auto.GetFocusedControl()
            return ((el.Name if el else "") or "").strip()
        except Exception:
            return ""

    def focused_type(self):
        try:
            el = auto.GetFocusedControl()
            return (el.ControlTypeName if el else "") or ""
        except Exception:
            return ""

    def wait_for_editable(self, timeout=FIELD_SETTLE_TIMEOUT):
        """Block until the focused control is an editable field.

        Without this the bot can start typing before a freshly opened
        compose form (or a field reached via Tab) has actually received
        focus - the text goes nowhere and the following Tabs land on the
        wrong fields, which looks like a skipped form.
        """
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.stop_event.is_set():
                return False
            if self.focused_type() in EDITABLE_TYPES:
                return True
            time.sleep(FIELD_POLL)
        return False

    def tab_until_compose(self):
        for i in range(MAX_TABS_TO_COMPOSE + 1):
            if self.stop_event.is_set():
                return False
            name = self.focused_name()
            if name.lower() == COMPOSE_TARGET or name.lower() == COMPOSE_ANOTHER_TAEGET:
                self.set_status(f"Compose focused after {i} tab(s)")
                return True
            if i == MAX_TABS_TO_COMPOSE:
                break
            self.tap(Key.tab)
        self.set_status(f"Compose not found within {MAX_TABS_TO_COMPOSE} tabs")
        return False

    def tab_until_subject(self):
        for i in range(MAX_TABS_TO_SUBJECT + 1):
            if self.stop_event.is_set():
                return False
            if SUBJECT_TARGET in self.focused_name().lower():
                self.set_status(f"Subject focused after {i} tab(s)")
                return True
            if i == MAX_TABS_TO_SUBJECT:
                break
            self.tap(Key.tab)
        self.set_status(f"Subject not found within {MAX_TABS_TO_SUBJECT} tabs")
        return False

    def shift_tab_until_send(self):
        for i in range(MAX_TABS_TO_SEND + 1):
            if self.stop_event.is_set():
                return False
            name = self.focused_name()
            if name.lower() == SEND_TARGET.lower():
                self.set_status(f"Send focused after {i} shift+tab(s)")
                return True
            if i == MAX_TABS_TO_SEND:
                break
            self.tap_shift_tab()
        self.set_status(f"Send not found within {MAX_TABS_TO_SEND} shift+tabs")
        return False

    def type_text(self, text):
        if text is None:
            return True
        for ch in str(text):
            if self.stop_event.is_set():
                return False
            self.kb.type(ch)
        time.sleep(KEY_DELAY)
        return True

    def run_bot(self, n, max_num=0):
        if self.next_round > n:
            self.next_round = 1
        start = self.next_round
        verb = "Resuming" if start > 1 else "Starting"
        self.set_status(f"{verb} from round {start} in {START_DELAY:.1f}s - focus target window, release Alt")
        time.sleep(START_DELAY)
        if self.stop_event.is_set():
            self.set_status(f"Stopped - will resume from round {self.next_round}")
            return

        for i in range(start, n + 1):
            # Remember this round so a stop here replays from it next Start.
            self.next_round = i
            if self.stop_event.is_set():
                self.set_status(f"Stopped - will resume from round {i}")
                return
            row = self.rows[i - 1]
            self.set_status(f"Round {i}/{n}: tabbing to Compose...")
            if not self.tab_until_compose():
                return

            self.set_status(f"Round {i}/{n}: {row.get('email', '')}")
            self.tap(Key.enter)
            if not self.type_text(row.get("email")):
                break
            if not self.tab_until_subject():
                return
            if not self.type_text(row.get("subject")):
                break
            self.tap(Key.tab)
            if not self.type_text(row.get("body")):
                break
            self.set_status(f"Round {i}/{n}: shift+tabbing to Send...")
            if not self.shift_tab_until_send():
                return
            self.tap(Key.enter)

            # Round fully sent - next Start should begin at the following round.
            self.next_round = i + 1

            # Every MAX_NUM rounds, fire Alt+F4 (0 disables).
            if max_num and i % max_num == 0:
                self.set_status(f"Round {i}/{n}: Alt+F4 (every {max_num})")
                self.tap_alt_f4()

            if i < n:
                time.sleep(ROUND_DELAY)

        if self.stop_event.is_set():
            self.set_status(f"Stopped - will resume from round {self.next_round}")
        else:
            self.next_round = 1
            self.set_status(f"Done - {n} rounds")

    def on_close(self):
        self.stop_event.set()
        try:
            self.hotkeys.stop()
        except Exception:
            pass
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    MailBot().run()
