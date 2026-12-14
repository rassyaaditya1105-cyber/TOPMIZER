"""
TOPMIZER - Ultimate PC Optimization Engine
Windows 10/11 desktop utility.

Safety notes:
- Monitoring uses psutil.
- Temporary-file cleanup is limited to the current user's TEMP directory.
- Cleanup skips files modified in the last 7 days and asks for confirmation.
- Gaming Mode changes only the selected process to HIGH priority (never REALTIME).
- No Windows services, Defender, Update, registry, or startup settings are modified.
"""

import os
import sys
import time
import shutil
import threading
import subprocess
from pathlib import Path
from datetime import datetime

try:
    import psutil
except ImportError:
    psutil = None

import tkinter as tk
from tkinter import ttk, messagebox


BG = "#090910"
PANEL = "#12121f"
PANEL2 = "#19192b"
PURPLE = "#8b28ff"
PURPLE2 = "#5b16c9"
TEXT = "#f4f0ff"
MUTED = "#aaa4bd"
GREEN = "#22e879"
ORANGE = "#ffbd45"
RED = "#ff5b75"


class TopmizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("TOPMIZER - Ultimate PC Optimization Engine")
        self.root.geometry("1180x760")
        self.root.minsize(980, 650)
        self.root.configure(bg=BG)
        self.last_net = None
        self.last_net_time = None
        self._configure_style()
        self._build_ui()
        self.log("TOPMIZER started. Monitoring is ready.")
        if psutil is None:
            self.log("WARNING: psutil is missing. Install dependencies with requirements.txt.")
        else:
            psutil.cpu_percent(interval=None)
        self.refresh_metrics()

    def _configure_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TCombobox", fieldbackground=PANEL2, background=PANEL2,
                        foreground=TEXT, arrowcolor=TEXT)
        style.map("TCombobox", fieldbackground=[("readonly", PANEL2)],
                  foreground=[("readonly", TEXT)])

    def _build_ui(self):
        header = tk.Frame(self.root, bg=BG, height=78)
        header.pack(fill="x", padx=22, pady=(16, 8))
        header.pack_propagate(False)

        logo = tk.Canvas(header, width=58, height=58, bg=BG, highlightthickness=0)
        logo.pack(side="left", padx=(0, 12))
        logo.create_text(29, 28, text="T", fill=PURPLE, font=("Segoe UI", 42, "bold"))
        brand = tk.Frame(header, bg=BG)
        brand.pack(side="left", anchor="center")
        tk.Label(brand, text="TOPMIZER", fg=TEXT, bg=BG,
                 font=("Segoe UI", 25, "bold")).pack(anchor="w")
        tk.Label(brand, text="ULTIMATE PC OPTIMIZATION ENGINE", fg=MUTED, bg=BG,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")

        self.status_label = tk.Label(header, text="● SYSTEM MONITORING",
                                     fg=GREEN, bg=BG, font=("Segoe UI", 10, "bold"))
        self.status_label.pack(side="right", padx=8)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=22, pady=8)

        sidebar = tk.Frame(body, bg=PANEL, width=190, highlightbackground="#30234b",
                           highlightthickness=1)
        sidebar.pack(side="left", fill="y", padx=(0, 14))
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="NAVIGATION", fg=MUTED, bg=PANEL,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=17, pady=(20, 12))
        for name in ["Dashboard", "CPU Monitor", "RAM Monitor", "Storage Cleaner",
                     "Gaming Mode", "Network Monitor", "About"]:
            self._nav_button(sidebar, name)

        main = tk.Frame(body, bg=BG)
        main.pack(side="left", fill="both", expand=True)

        hero = tk.Frame(main, bg=PANEL, highlightbackground=PURPLE2, highlightthickness=1)
        hero.pack(fill="x", pady=(0, 12))
        tk.Label(hero, text="WELCOME TO TOPMIZER", fg=TEXT, bg=PANEL,
                 font=("Segoe UI", 19, "bold")).pack(anchor="w", padx=20, pady=(15, 2))
        tk.Label(hero, text="Monitor your PC and run careful, transparent maintenance tasks.",
                 fg=MUTED, bg=PANEL, font=("Segoe UI", 10)).pack(anchor="w", padx=20, pady=(0, 14))

        self._button(hero, "⟡  START TOPMIZER SCAN", self.run_scan,
                     bg=PURPLE2).pack(fill="x", padx=18, pady=(0, 16), ipady=7)

        metrics = tk.Frame(main, bg=BG)
        metrics.pack(fill="x", pady=(0, 12))
        self.metric_vars = {}
        for key, title in [("cpu", "CPU USAGE"), ("ram", "MEMORY"), ("disk", "SYSTEM DRIVE"), ("gpu", "GPU")]:
            card = tk.Frame(metrics, bg=PANEL, highlightbackground="#30234b", highlightthickness=1)
            card.pack(side="left", fill="both", expand=True, padx=(0, 9))
            tk.Label(card, text=title, fg=MUTED, bg=PANEL,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=13, pady=(13, 5))
            var = tk.StringVar(value="--")
            self.metric_vars[key] = var
            tk.Label(card, textvariable=var, fg=TEXT, bg=PANEL,
                     font=("Segoe UI", 23, "bold")).pack(anchor="w", padx=13)
            sub = {"cpu": "Processor load", "ram": "Used / total memory",
                   "disk": "Used / total space", "gpu": "NVIDIA only, if available"}[key]
            tk.Label(card, text=sub, fg=MUTED, bg=PANEL,
                     font=("Segoe UI", 8)).pack(anchor="w", padx=13, pady=(0, 13))

        lower = tk.Frame(main, bg=BG)
        lower.pack(fill="both", expand=True)

        left = tk.Frame(lower, bg=PANEL, highlightbackground="#30234b", highlightthickness=1)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))
        tk.Label(left, text="QUICK TOOLS", fg=TEXT, bg=PANEL,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=16, pady=(15, 10))
        self._button(left, "CLEAN TEMPORARY FILES", self.clean_temp).pack(fill="x", padx=14, pady=5)
        self._button(left, "GAMING MODE (SELECT PROCESS)", self.open_gaming).pack(fill="x", padx=14, pady=5)
        self._button(left, "REFRESH SYSTEM METRICS", self.refresh_metrics).pack(fill="x", padx=14, pady=5)
        tk.Label(left, text="Cleanup only targets your user TEMP folder.\nRecent files are skipped.",
                 fg=MUTED, bg=PANEL, justify="left",
                 font=("Segoe UI", 8)).pack(anchor="w", padx=16, pady=(12, 15))

        right = tk.Frame(lower, bg=PANEL, highlightbackground="#30234b", highlightthickness=1)
        right.pack(side="left", fill="both", expand=True)
        log_head = tk.Frame(right, bg=PANEL)
        log_head.pack(fill="x", padx=14, pady=(13, 5))
        tk.Label(log_head, text="LIVE SYSTEM CONSOLE", fg=TEXT, bg=PANEL,
                 font=("Segoe UI", 12, "bold")).pack(side="left")
        self._button(log_head, "CLEAR", self.clear_log, small=True).pack(side="right")
        self.console = tk.Text(right, bg="#07070d", fg="#d8d2e8", insertbackground=TEXT,
                               relief="flat", wrap="word", font=("Consolas", 9),
                               height=14, padx=10, pady=10)
        self.console.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        self.console.tag_configure("good", foreground=GREEN)
        self.console.tag_configure("warn", foreground=ORANGE)
        self.console.tag_configure("bad", foreground=RED)

        footer = tk.Label(self.root, text="TOPMIZER  •  Windows 10/11  •  Safe maintenance tools",
                          fg=MUTED, bg=BG, font=("Segoe UI", 8))
        footer.pack(anchor="w", padx=25, pady=(0, 12))

    def _nav_button(self, parent, name):
        self._button(parent, name, lambda: self.nav_action(name), bg=PANEL,
                     fg=TEXT, anchor="w").pack(fill="x", padx=9, pady=3, ipady=4)

    def _button(self, parent, text, command, bg=PANEL2, fg=TEXT, anchor="center", small=False):
        return tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                         activebackground=PURPLE, activeforeground="white",
                         relief="flat", bd=0, cursor="hand2", anchor=anchor,
                         font=("Segoe UI", 9 if small else 10, "bold"),
                         padx=10, pady=7)

    def log(self, message, tag=None):
        if not hasattr(self, "console"):
            return
        stamp = datetime.now().strftime("%H:%M:%S")
        self.console.insert("end", f"[{stamp}]  {message}\n", tag or "")
        self.console.see("end")

    def clear_log(self):
        self.console.delete("1.0", "end")

    def nav_action(self, name):
        actions = {
            "Dashboard": "Dashboard is active.",
            "CPU Monitor": "CPU usage is shown in the dashboard and refreshes automatically.",
            "RAM Monitor": "Memory usage is shown in the dashboard.",
            "Storage Cleaner": "Use CLEAN TEMPORARY FILES to review safe cleanup results.",
            "Gaming Mode": self.open_gaming,
            "Network Monitor": self.show_network,
            "About": lambda: messagebox.showinfo("About TOPMIZER",
                "TOPMIZER - Ultimate PC Optimization Engine\n"
                "A lightweight Windows monitoring and safe-maintenance utility.\n\n"
                "It does not promise artificial FPS gains or disable Windows security features.")
        }
        action = actions.get(name)
        if callable(action):
            action()
        elif action:
            self.log(action)

    def refresh_metrics(self):
        if psutil is None:
            for var in self.metric_vars.values():
                var.set("Install psutil")
            self.root.after(5000, self.refresh_metrics)
            return
        try:
            cpu = psutil.cpu_percent(interval=None)
            mem = psutil.virtual_memory()
            disk_root = os.environ.get("SystemDrive", "C:") + "\\"
            disk = psutil.disk_usage(disk_root)
            self.metric_vars["cpu"].set(f"{cpu:.0f}%")
            self.metric_vars["ram"].set(f"{mem.percent:.0f}%")
            self.metric_vars["disk"].set(f"{disk.percent:.0f}%")
            gpu = self.get_gpu_usage()
            self.metric_vars["gpu"].set(gpu)
        except Exception as exc:
            self.log(f"Metric read issue: {exc}", "warn")
        self.root.after(2500, self.refresh_metrics)

    def get_gpu_usage(self):
        if os.name != "nt":
            return "N/A"
        try:
            result = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu",
                                     "--format=csv,noheader,nounits"],
                                    capture_output=True, text=True, timeout=2)
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip().splitlines()[0] + "%"
        except Exception:
            pass
        return "N/A"

    def run_scan(self):
        self.log("Starting system scan...")
        if psutil:
            cpu = psutil.cpu_percent(interval=0.4)
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\")
            self.log(f"CPU load: {cpu:.1f}%")
            self.log(f"Memory: {mem.percent:.1f}% used ({mem.used // (1024**3)} GB / {mem.total // (1024**3)} GB)")
            self.log(f"System drive: {disk.percent:.1f}% used")
            self.log("Scan completed. No system settings were changed.", "good")
        else:
            self.log("psutil is not installed. Run: pip install -r requirements.txt", "warn")

    def clean_temp(self):
        temp_dir = Path(os.environ.get("TEMP", ""))
        if not temp_dir.is_dir():
            messagebox.showwarning("TOPMIZER", "User TEMP folder could not be found.")
            return
        cutoff = time.time() - (7 * 24 * 60 * 60)
        candidates = []
        total = 0
        for item in temp_dir.iterdir():
            try:
                if item.is_file() and item.stat().st_mtime < cutoff:
                    candidates.append(item)
                    total += item.stat().st_size
            except (OSError, PermissionError):
                continue
        mb = total / (1024 * 1024)
        if not candidates:
            messagebox.showinfo("TOPMIZER", "No eligible old temporary files were found.")
            self.log("Temp cleanup: no eligible files found.")
            return
        ok = messagebox.askyesno("Confirm safe cleanup",
            f"TOPMIZER found {len(candidates)} files older than 7 days in:\n{temp_dir}\n\n"
            f"Approximate size: {mb:.1f} MB\n\nDelete these files? Files in use will be skipped.")
        if not ok:
            self.log("Temp cleanup cancelled by user.", "warn")
            return
        deleted = 0
        freed = 0
        for item in candidates:
            try:
                size = item.stat().st_size
                item.unlink()
                deleted += 1
                freed += size
            except (OSError, PermissionError):
                pass
        self.log(f"Temp cleanup finished: {deleted} files, {freed / (1024*1024):.1f} MB freed.", "good")

    def open_gaming(self):
        if psutil is None:
            messagebox.showwarning("TOPMIZER", "Install psutil first: pip install -r requirements.txt")
            return
        win = tk.Toplevel(self.root)
        win.title("TOPMIZER - Gaming Mode")
        win.configure(bg=BG)
        win.geometry("540x250")
        tk.Label(win, text="GAMING MODE", fg=TEXT, bg=BG,
                 font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=18, pady=(18, 5))
        tk.Label(win, text="Choose a running process. TOPMIZER sets it to HIGH priority only.",
                 fg=MUTED, bg=BG, font=("Segoe UI", 9)).pack(anchor="w", padx=18, pady=(0, 12))
        processes = []
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                name = proc.info.get("name") or "Unknown"
                if name.lower().endswith((".exe", "")):
                    processes.append(f'{proc.info["pid"]} | {name}')
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        processes.sort(key=str.lower)
        selected = tk.StringVar()
        combo = ttk.Combobox(win, textvariable=selected, values=processes,
                             state="readonly", width=65)
        combo.pack(padx=18, fill="x")
        if processes:
            combo.current(0)
        def apply_priority():
            try:
                pid = int(selected.get().split("|", 1)[0].strip())
                proc = psutil.Process(pid)
                proc.nice(psutil.HIGH_PRIORITY_CLASS if os.name == "nt" else 10)
                self.log(f"Gaming Mode: HIGH priority applied to {proc.name()} (PID {pid}).", "good")
                messagebox.showinfo("TOPMIZER", "High priority applied. Restart the game or restore Normal priority if needed.")
            except Exception as exc:
                self.log(f"Could not change process priority: {exc}", "warn")
                messagebox.showwarning("TOPMIZER", f"Could not change priority:\n{exc}\n\nTry running TOPMIZER as administrator.")
        self._button(win, "APPLY HIGH PRIORITY", apply_priority, bg=PURPLE2).pack(padx=18, pady=16, fill="x")
        tk.Label(win, text="Never uses REALTIME priority. Some protected processes cannot be changed.",
                 fg=ORANGE, bg=BG, font=("Segoe UI", 8)).pack(anchor="w", padx=18)

    def show_network(self):
        if psutil is None:
            return
        stats = psutil.net_io_counters()
        messagebox.showinfo("Network Monitor",
            f"Data sent: {stats.bytes_sent / (1024**2):.1f} MB\n"
            f"Data received: {stats.bytes_recv / (1024**2):.1f} MB\n\n"
            "These are cumulative counters since the last system start.")

def main():
    if os.name != "nt":
        print("TOPMIZER is designed for Windows 10/11.")
    root = tk.Tk()
    app = TopmizerApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
