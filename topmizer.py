"""
TOPMIZER - PC Monitoring & Safe Maintenance
Windows 10/11 desktop utility.

Safety design:
- Uses psutil only for read-only CPU, memory, disk, and process information.
- Does not make network requests.
- Does not launch subprocesses or shell commands.
- Does not change process priorities, services, registry, startup items,
  Windows Update, or Microsoft Defender settings.
- TEMP cleanup is limited to the current user's TEMP directory,
  skips files newer than 7 days, and requires explicit confirmation.
"""

import os
import time
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

try:
    import psutil
except ImportError:
    psutil = None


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
        self.root.title("TOPMIZER - PC Monitoring & Safe Maintenance")
        self.root.geometry("1180x760")
        self.root.minsize(980, 650)
        self.root.configure(bg=BG)
        self._configure_style()
        self._build_ui()
        self.log("TOPMIZER started. Read-only monitoring is ready.", "good")
        if psutil is None:
            self.log("psutil is missing. Install dependencies from requirements.txt.", "warn")
        else:
            psutil.cpu_percent(interval=None)
        self.refresh_metrics()

    def _configure_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "TCombobox",
            fieldbackground=PANEL2,
            background=PANEL2,
            foreground=TEXT,
            arrowcolor=TEXT,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", PANEL2)],
            foreground=[("readonly", TEXT)],
        )

    def _build_ui(self):
        header = tk.Frame(self.root, bg=BG, height=78)
        header.pack(fill="x", padx=22, pady=(16, 8))
        header.pack_propagate(False)

        logo = tk.Canvas(header, width=58, height=58, bg=BG, highlightthickness=0)
        logo.pack(side="left", padx=(0, 12))
        logo.create_text(29, 28, text="T", fill=PURPLE, font=("Segoe UI", 42, "bold"))

        brand = tk.Frame(header, bg=BG)
        brand.pack(side="left", anchor="center")
        tk.Label(
            brand, text="TOPMIZER", fg=TEXT, bg=BG,
            font=("Segoe UI", 25, "bold")
        ).pack(anchor="w")
        tk.Label(
            brand, text="PC MONITORING & SAFE MAINTENANCE",
            fg=MUTED, bg=BG, font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")

        self.status_label = tk.Label(
            header, text="● SYSTEM MONITORING", fg=GREEN, bg=BG,
            font=("Segoe UI", 10, "bold")
        )
        self.status_label.pack(side="right", padx=8)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=22, pady=8)

        sidebar = tk.Frame(
            body, bg=PANEL, width=190,
            highlightbackground="#30234b", highlightthickness=1
        )
        sidebar.pack(side="left", fill="y", padx=(0, 14))
        sidebar.pack_propagate(False)
        tk.Label(
            sidebar, text="NAVIGATION", fg=MUTED, bg=PANEL,
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=17, pady=(20, 12))

        for name in [
            "Dashboard", "CPU Monitor", "RAM Monitor",
            "Storage Cleaner", "Process Viewer", "Network Stats", "About"
        ]:
            self._nav_button(sidebar, name)

        main = tk.Frame(body, bg=BG)
        main.pack(side="left", fill="both", expand=True)

        hero = tk.Frame(
            main, bg=PANEL, highlightbackground=PURPLE2, highlightthickness=1
        )
        hero.pack(fill="x", pady=(0, 12))
        tk.Label(
            hero, text="WELCOME TO TOPMIZER", fg=TEXT, bg=PANEL,
            font=("Segoe UI", 19, "bold")
        ).pack(anchor="w", padx=20, pady=(15, 2))
        tk.Label(
            hero,
            text="Monitor your PC and run carefully limited maintenance tasks.",
            fg=MUTED, bg=PANEL, font=("Segoe UI", 10)
        ).pack(anchor="w", padx=20, pady=(0, 14))
        self._button(
            hero, "⟡  START SYSTEM SCAN", self.run_scan, bg=PURPLE2
        ).pack(fill="x", padx=18, pady=(0, 16), ipady=7)

        metrics = tk.Frame(main, bg=BG)
        metrics.pack(fill="x", pady=(0, 12))
        self.metric_vars = {}

        for key, title in [
            ("cpu", "CPU USAGE"),
            ("ram", "MEMORY"),
            ("disk", "SYSTEM DRIVE"),
            ("gpu", "GPU"),
        ]:
            card = tk.Frame(
                metrics, bg=PANEL,
                highlightbackground="#30234b", highlightthickness=1
            )
            card.pack(side="left", fill="both", expand=True, padx=(0, 9))
            tk.Label(
                card, text=title, fg=MUTED, bg=PANEL,
                font=("Segoe UI", 9, "bold")
            ).pack(anchor="w", padx=13, pady=(13, 5))
            var = tk.StringVar(value="--")
            self.metric_vars[key] = var
            tk.Label(
                card, textvariable=var, fg=TEXT, bg=PANEL,
                font=("Segoe UI", 23, "bold")
            ).pack(anchor="w", padx=13)
            sub = {
                "cpu": "Processor load",
                "ram": "Used / total memory",
                "disk": "Used / total space",
                "gpu": "Not queried in safe build",
            }[key]
            tk.Label(
                card, text=sub, fg=MUTED, bg=PANEL,
                font=("Segoe UI", 8)
            ).pack(anchor="w", padx=13, pady=(0, 13))

        lower = tk.Frame(main, bg=BG)
        lower.pack(fill="both", expand=True)

        left = tk.Frame(
            lower, bg=PANEL,
            highlightbackground="#30234b", highlightthickness=1
        )
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))
        tk.Label(
            left, text="SAFE TOOLS", fg=TEXT, bg=PANEL,
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", padx=16, pady=(15, 10))
        self._button(
            left, "REVIEW OLD TEMP FILES", self.clean_temp
        ).pack(fill="x", padx=14, pady=5)
        self._button(
            left, "VIEW RUNNING PROCESSES", self.show_processes
        ).pack(fill="x", padx=14, pady=5)
        self._button(
            left, "REFRESH SYSTEM METRICS", self.refresh_metrics
        ).pack(fill="x", padx=14, pady=5)
        tk.Label(
            left,
            text="Cleanup is limited to your user TEMP folder.\n"
                 "Files modified in the last 7 days are skipped.\n"
                 "No automatic cleanup is performed.",
            fg=MUTED, bg=PANEL, justify="left",
            font=("Segoe UI", 8)
        ).pack(anchor="w", padx=16, pady=(12, 15))

        right = tk.Frame(
            lower, bg=PANEL,
            highlightbackground="#30234b", highlightthickness=1
        )
        right.pack(side="left", fill="both", expand=True)
        log_head = tk.Frame(right, bg=PANEL)
        log_head.pack(fill="x", padx=14, pady=(13, 5))
        tk.Label(
            log_head, text="LIVE SYSTEM CONSOLE", fg=TEXT, bg=PANEL,
            font=("Segoe UI", 12, "bold")
        ).pack(side="left")
        self._button(
            log_head, "CLEAR", self.clear_log, small=True
        ).pack(side="right")
        self.console = tk.Text(
            right, bg="#07070d", fg="#d8d2e8", insertbackground=TEXT,
            relief="flat", wrap="word", font=("Consolas", 9),
            height=14, padx=10, pady=10
        )
        self.console.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        self.console.tag_configure("good", foreground=GREEN)
        self.console.tag_configure("warn", foreground=ORANGE)
        self.console.tag_configure("bad", foreground=RED)

        tk.Label(
            self.root,
            text="TOPMIZER  •  Windows 10/11  •  No network or system-setting changes",
            fg=MUTED, bg=BG, font=("Segoe UI", 8)
        ).pack(anchor="w", padx=25, pady=(0, 12))

    def _nav_button(self, parent, name):
        self._button(
            parent, name, lambda: self.nav_action(name),
            bg=PANEL, fg=TEXT, anchor="w"
        ).pack(fill="x", padx=9, pady=3, ipady=4)

    def _button(
        self, parent, text, command, bg=PANEL2, fg=TEXT,
        anchor="center", small=False
    ):
        return tk.Button(
            parent, text=text, command=command, bg=bg, fg=fg,
            activebackground=PURPLE, activeforeground="white",
            relief="flat", bd=0, cursor="hand2", anchor=anchor,
            font=("Segoe UI", 9 if small else 10, "bold"),
            padx=10, pady=7
        )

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
            "Dashboard": lambda: self.log("Dashboard is active."),
            "CPU Monitor": lambda: self.log("CPU usage is shown in the dashboard."),
            "RAM Monitor": lambda: self.log("Memory usage is shown in the dashboard."),
            "Storage Cleaner": self.clean_temp,
            "Process Viewer": self.show_processes,
            "Network Stats": self.show_network_stats,
            "About": lambda: messagebox.showinfo(
                "About TOPMIZER",
                "TOPMIZER - PC Monitoring & Safe Maintenance\n\n"
                "This build performs local monitoring only. "
                "It does not make network requests or change Windows security settings."
            ),
        }
        action = actions.get(name)
        if action:
            action()

    def refresh_metrics(self):
        if psutil is None:
            for var in self.metric_vars.values():
                var.set("Install psutil")
            self.root.after(5000, self.refresh_metrics)
            return

        try:
            cpu = psutil.cpu_percent(interval=None)
            mem = psutil.virtual_memory()
            drive = os.environ.get("SystemDrive", "C:") + "\\"
            disk = psutil.disk_usage(drive)
            self.metric_vars["cpu"].set(f"{cpu:.0f}%")
            self.metric_vars["ram"].set(f"{mem.percent:.0f}%")
            self.metric_vars["disk"].set(f"{disk.percent:.0f}%")
            self.metric_vars["gpu"].set("Not queried")
        except (OSError, RuntimeError) as exc:
            self.log(f"Metric read issue: {exc}", "warn")

        self.root.after(2500, self.refresh_metrics)

    def run_scan(self):
        self.log("Starting read-only system scan...")
        if psutil is None:
            self.log("psutil is not installed. Install requirements first.", "warn")
            return
        try:
            cpu = psutil.cpu_percent(interval=0.5)
            mem = psutil.virtual_memory()
            drive = os.environ.get("SystemDrive", "C:") + "\\"
            disk = psutil.disk_usage(drive)
            self.log(f"CPU load: {cpu:.1f}%")
            self.log(
                f"Memory: {mem.percent:.1f}% used "
                f"({mem.used // (1024**3)} GB / {mem.total // (1024**3)} GB)"
            )
            self.log(f"System drive: {disk.percent:.1f}% used")
            self.log("Scan completed. No system settings were changed.", "good")
        except (OSError, RuntimeError) as exc:
            self.log(f"Scan issue: {exc}", "warn")

    def clean_temp(self):
        raw_temp = os.environ.get("TEMP")
        if not raw_temp:
            messagebox.showwarning("TOPMIZER", "User TEMP folder was not found.")
            return

        temp_dir = Path(raw_temp).resolve()
        if not temp_dir.is_dir():
            messagebox.showwarning("TOPMIZER", "User TEMP folder is unavailable.")
            return

        cutoff = time.time() - (7 * 24 * 60 * 60)
        candidates = []
        total = 0

        try:
            for item in temp_dir.iterdir():
                try:
                    # Only regular files directly inside the user's TEMP folder.
                    if item.is_file() and not item.is_symlink():
                        stat = item.stat()
                        if stat.st_mtime < cutoff:
                            candidates.append(item)
                            total += stat.st_size
                except OSError:
                    continue
        except OSError as exc:
            messagebox.showwarning("TOPMIZER", f"Could not inspect TEMP folder:\n{exc}")
            return

        if not candidates:
            messagebox.showinfo("TOPMIZER", "No eligible old temporary files were found.")
            self.log("TEMP review: no eligible files found.")
            return

        mb = total / (1024 * 1024)
        ok = messagebox.askyesno(
            "Confirm cleanup",
            f"TOPMIZER found {len(candidates)} files older than 7 days in:\n"
            f"{temp_dir}\n\nApproximate size: {mb:.1f} MB\n\n"
            "Delete these files? Files in use will be skipped."
        )
        if not ok:
            self.log("TEMP cleanup cancelled by user.", "warn")
            return

        deleted = 0
        freed = 0
        for item in candidates:
            try:
                size = item.stat().st_size
                item.unlink()
                deleted += 1
                freed += size
            except OSError:
                continue

        self.log(
            f"TEMP cleanup finished: {deleted} files, "
            f"{freed / (1024 * 1024):.1f} MB freed.",
            "good"
        )

    def show_processes(self):
        if psutil is None:
            messagebox.showwarning("TOPMIZER", "Install psutil first.")
            return

        win = tk.Toplevel(self.root)
        win.title("TOPMIZER - Running Processes")
        win.configure(bg=BG)
        win.geometry("680x520")

        tk.Label(
            win, text="RUNNING PROCESSES (READ ONLY)",
            fg=TEXT, bg=BG, font=("Segoe UI", 14, "bold")
        ).pack(anchor="w", padx=16, pady=12)

        listing = tk.Listbox(
            win, bg=PANEL, fg=TEXT, selectbackground=PURPLE2,
            font=("Consolas", 9), height=24
        )
        listing.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        rows = []
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                name = proc.info.get("name") or "Unknown"
                rows.append((int(proc.info["pid"]), name))
            except (psutil.NoSuchProcess, psutil.AccessDenied, KeyError, TypeError):
                continue

        for pid, name in sorted(rows, key=lambda row: row[1].lower()):
            listing.insert("end", f"{pid:>7} | {name}")

        self.log(f"Displayed {len(rows)} running processes (read only).")

    def show_network_stats(self):
        if psutil is None:
            return
        try:
            stats = psutil.net_io_counters()
            messagebox.showinfo(
                "Local Network Counters",
                f"Data sent: {stats.bytes_sent / (1024**2):.1f} MB\n"
                f"Data received: {stats.bytes_recv / (1024**2):.1f} MB\n\n"
                "These are local cumulative counters since the last system start. "
                "TOPMIZER does not transmit this information."
            )
        except (OSError, RuntimeError) as exc:
            messagebox.showwarning("TOPMIZER", f"Could not read counters:\n{exc}")


def main():
    if os.name != "nt":
        print("TOPMIZER is designed for Windows 10/11.")
    root = tk.Tk()
    TopmizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
