#!/usr/bin/env python3
"""Serenity first-run setup.

Step 1: Welcome
Step 2: Connect to Wi-Fi (uses NetworkManager / nmcli)  ->  [Next]
Step 3: Download Serenity assets from GitHub with a progress bar
Step 4: Done

Needs: python, tk (sudo pacman -S tk), networkmanager.
"""

import io
import os
import shutil
import subprocess
import threading
import tkinter as tk
import urllib.request
import zipfile
from tkinter import ttk

REPO = "passmeplss/serenity"
ZIP_URL = f"https://github.com/{REPO}/archive/refs/heads/main.zip"

HOME = os.path.expanduser("~")
DATA_DIR = os.path.join(HOME, ".local", "share", "serenity")
CONFIG_DIR = os.path.join(HOME, ".config", "serenity")
QTILE_DIR = os.path.join(HOME, ".config", "qtile")
DONE_FLAG = os.path.join(CONFIG_DIR, ".setup-done")

BG = "#0f172a"
BG_ALT = "#1e293b"
FG = "#e2e8f0"
MUTED = "#94a3b8"
ACCENT = "#7dd3fc"
FONT = "Inter"


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def is_online():
    r = run(["nmcli", "-t", "-g", "CONNECTIVITY", "general"])
    return r.stdout.strip() in ("full", "limited", "portal")


def scan_wifi():
    run(["nmcli", "dev", "wifi", "rescan"])
    r = run(["nmcli", "-t", "-f", "SSID,SIGNAL,SECURITY", "dev", "wifi", "list"])
    seen, out = set(), []
    for line in r.stdout.splitlines():
        parts = line.replace("\\:", "\x00").split(":")
        if len(parts) < 3:
            continue
        ssid = parts[0].replace("\x00", ":")
        if not ssid or ssid in seen:
            continue
        seen.add(ssid)
        out.append((ssid, parts[1], parts[2] or "open"))
    out.sort(key=lambda x: int(x[1] or 0), reverse=True)
    return out


class Wizard(tk.Tk):
    def __init__(self):
        super().__init__(className="serenity-setup")
        self.title("Serenity Setup")
        self.geometry("560x460")
        self.configure(bg=BG)
        self.resizable(False, False)

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TProgressbar", troughcolor=BG_ALT, background=ACCENT, thickness=18)
        style.configure("Treeview", background=BG_ALT, fieldbackground=BG_ALT,
                        foreground=FG, rowheight=28, borderwidth=0, font=(FONT, 11))
        style.configure("Treeview.Heading", background=BG, foreground=MUTED, font=(FONT, 10))
        style.map("Treeview", background=[("selected", "#334155")])

        self.container = tk.Frame(self, bg=BG)
        self.container.pack(fill="both", expand=True, padx=28, pady=24)

        self.logo = None
        logo_path = os.path.join(DATA_DIR, "icons", "serenity-logo-512.png")
        if not os.path.exists(logo_path):
            logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "..", "assets", "icons", "serenity-logo-512.png")
        try:
            img = tk.PhotoImage(file=logo_path)
            factor = max(1, img.width() // 96)
            self.logo = img.subsample(factor, factor)
        except Exception:
            self.logo = None

        self.show_welcome()

    # ---------- helpers ----------
    def clear(self):
        for w in self.container.winfo_children():
            w.destroy()

    def label(self, text, size=12, color=FG, bold=False, **kw):
        font = (FONT, size, "bold") if bold else (FONT, size)
        return tk.Label(self.container, text=text, font=font, fg=color, bg=BG, **kw)

    def button(self, parent, text, command, primary=True):
        return tk.Button(
            parent, text=text, command=command, font=(FONT, 11, "bold"),
            bg=ACCENT if primary else BG_ALT, fg=BG if primary else FG,
            activebackground="#bae6fd" if primary else "#334155",
            activeforeground=BG if primary else FG,
            relief="flat", bd=0, padx=22, pady=8, cursor="hand2",
        )

    # ---------- step 1: welcome ----------
    def show_welcome(self):
        self.clear()
        if self.logo:
            tk.Label(self.container, image=self.logo, bg=BG).pack(pady=(10, 6))
        self.label("Welcome to Serenity", 22, bold=True).pack()
        self.label("A calm, simple desktop. Let's get you set up.", 12, MUTED).pack(pady=(6, 0))
        self.button(self.container, "Get started", self.show_wifi).pack(side="bottom", pady=10)

    # ---------- step 2: wifi ----------
    def show_wifi(self):
        self.clear()
        self.label("Connect to the internet", 18, bold=True).pack(anchor="w")
        self.label("Pick your Wi-Fi network. Already on ethernet? Just press Next.",
                   10, MUTED).pack(anchor="w", pady=(2, 10))

        cols = ("ssid", "signal", "security")
        self.tree = ttk.Treeview(self.container, columns=cols, show="headings", height=7)
        self.tree.heading("ssid", text="Network")
        self.tree.heading("signal", text="Signal")
        self.tree.heading("security", text="Security")
        self.tree.column("ssid", width=260)
        self.tree.column("signal", width=70, anchor="center")
        self.tree.column("security", width=110)
        self.tree.pack(fill="x")

        row = tk.Frame(self.container, bg=BG)
        row.pack(fill="x", pady=(10, 0))
        self.pw = tk.Entry(row, show="•", font=(FONT, 11), bg=BG_ALT, fg=FG,
                           insertbackground=FG, relief="flat")
        self.pw.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        self.button(row, "Connect", self.connect, primary=False).pack(side="left")

        self.status = self.label("Scanning...", 10, MUTED)
        self.status.pack(anchor="w", pady=(8, 0))

        bottom = tk.Frame(self.container, bg=BG)
        bottom.pack(side="bottom", fill="x")
        self.button(bottom, "Rescan", self.rescan, primary=False).pack(side="left")
        self.next_btn = self.button(bottom, "Next", self.show_download)
        self.next_btn.pack(side="right")

        self.rescan()
        self.refresh_online()

    def rescan(self):
        self.status.config(text="Scanning...")
        threading.Thread(target=self._scan_thread, daemon=True).start()

    def _scan_thread(self):
        nets = scan_wifi()
        self.after(0, lambda: self._fill(nets))

    def _fill(self, nets):
        self.tree.delete(*self.tree.get_children())
        for ssid, sig, sec in nets:
            self.tree.insert("", "end", values=(ssid, f"{sig}%", sec))
        self.status.config(text=f"{len(nets)} networks found" if nets else "No networks found")

    def connect(self):
        sel = self.tree.selection()
        if not sel:
            self.status.config(text="Select a network first", fg="#fca5a5")
            return
        ssid = self.tree.item(sel[0])["values"][0]
        password = self.pw.get()
        self.status.config(text=f"Connecting to {ssid}...", fg=MUTED)

        def work():
            cmd = ["nmcli", "dev", "wifi", "connect", str(ssid)]
            if password:
                cmd += ["password", password]
            r = run(cmd)
            ok = r.returncode == 0
            msg = f"Connected to {ssid}" if ok else (r.stderr.strip() or "Could not connect")
            self.after(0, lambda: self.status.config(text=msg, fg="#86efac" if ok else "#fca5a5"))

        threading.Thread(target=work, daemon=True).start()

    def refresh_online(self):
        if not hasattr(self, "next_btn") or not self.next_btn.winfo_exists():
            return
        self.after(3000, self.refresh_online)

    # ---------- step 3: download ----------
    def show_download(self):
        if not is_online():
            self.status.config(text="No internet yet - connect first, then press Next", fg="#fca5a5")
            return
        self.clear()
        self.label("Downloading Serenity", 18, bold=True).pack(anchor="w")
        self.label(f"Fetching assets from github.com/{REPO}", 10, MUTED).pack(anchor="w", pady=(2, 24))

        self.bar = ttk.Progressbar(self.container, length=480, mode="determinate", maximum=100)
        self.bar.pack(pady=(30, 8))
        self.dl_label = self.label("Starting...", 11, MUTED)
        self.dl_label.pack()

        threading.Thread(target=self._download_thread, daemon=True).start()

    def _set(self, pct, text):
        self.after(0, lambda: (self.bar.config(value=pct), self.dl_label.config(text=text)))

    def _download_thread(self):
        try:
            self._set(0, "Connecting to GitHub...")
            req = urllib.request.Request(ZIP_URL, headers={"User-Agent": "serenity-setup"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                total = int(resp.headers.get("Content-Length") or 0)
                buf, got = io.BytesIO(), 0
                while True:
                    chunk = resp.read(64 * 1024)
                    if not chunk:
                        break
                    buf.write(chunk)
                    got += len(chunk)
                    if total:
                        self._set(got / total * 85, f"Downloading... {got // 1024} KB of {total // 1024} KB")
                    else:
                        self._set(min(85, got / 40000), f"Downloading... {got // 1024} KB")

            self._set(88, "Unpacking...")
            with zipfile.ZipFile(buf) as z:
                top = z.namelist()[0].split("/")[0]
                tmp = os.path.join(CONFIG_DIR, "_download")
                shutil.rmtree(tmp, ignore_errors=True)
                z.extractall(tmp)
            src = os.path.join(tmp, top)

            self._set(94, "Installing...")
            os.makedirs(DATA_DIR, exist_ok=True)
            os.makedirs(QTILE_DIR, exist_ok=True)
            for sub in ("assets/icons", "wizard"):
                s = os.path.join(src, sub)
                if os.path.isdir(s):
                    d = os.path.join(DATA_DIR, os.path.basename(sub))
                    shutil.rmtree(d, ignore_errors=True)
                    shutil.copytree(s, d)
            wall = os.path.join(src, "assets", "wallpaper.png")
            if os.path.exists(wall):
                shutil.copy(wall, os.path.join(DATA_DIR, "wallpaper.png"))
            cfg = os.path.join(src, "config", "config.py")
            if os.path.exists(cfg):
                if os.path.exists(os.path.join(QTILE_DIR, "config.py")):
                    shutil.copy(os.path.join(QTILE_DIR, "config.py"),
                                os.path.join(QTILE_DIR, "config.py.bak"))
                shutil.copy(cfg, os.path.join(QTILE_DIR, "config.py"))
            shutil.rmtree(tmp, ignore_errors=True)

            os.makedirs(CONFIG_DIR, exist_ok=True)
            open(DONE_FLAG, "w").close()
            self._set(100, "All done!")
            self.after(600, self.show_done)
        except Exception as e:  # noqa: BLE001
            self.after(0, lambda: self.show_error(str(e)))

    def show_error(self, msg):
        self.clear()
        self.label("Something went wrong", 18, bold=True).pack(anchor="w")
        self.label(msg, 10, "#fca5a5", wraplength=480, justify="left").pack(anchor="w", pady=12)
        self.label("Check your connection and that the GitHub repo is public\nand has a 'main' branch with files pushed.",
                   10, MUTED, justify="left").pack(anchor="w")
        self.button(self.container, "Try again", self.show_download).pack(side="bottom")

    # ---------- step 4: done ----------
    def show_done(self):
        self.clear()
        if self.logo:
            tk.Label(self.container, image=self.logo, bg=BG).pack(pady=(10, 6))
        self.label("You're all set", 22, bold=True).pack()
        self.label("Press Super+Ctrl+R to reload Serenity and apply your new look.",
                   11, MUTED, wraplength=460).pack(pady=(6, 0))
        self.button(self.container, "Finish", self.destroy).pack(side="bottom", pady=10)


if __name__ == "__main__":
    os.makedirs(CONFIG_DIR, exist_ok=True)
    Wizard().mainloop()
