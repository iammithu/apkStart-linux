"""Tk-based Linux desktop UI. No pip dependencies; uses system Tk 8.6."""
from __future__ import annotations

import queue
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Any

from .config import shared_dir
from .service import ApkStartService


BG = "#111827"
PANEL = "#1f2937"
PANEL2 = "#273449"
TEXT = "#f3f4f6"
MUTED = "#9ca3af"
ACCENT = "#5eead4"
DANGER = "#f87171"


class ApkStartWindow:
    def __init__(self, root: tk.Tk, service: ApkStartService | None = None) -> None:
        self.root = root
        self.service = service or ApkStartService()
        self.events: queue.Queue[tuple[Callable[[Any], None] | None, Any, BaseException | None]] = queue.Queue()
        self._busy = False
        self._status_values: dict[str, ttk.Label] = {}
        self._build()
        self.refresh_apps()
        self.refresh_status()
        self.root.after(150, self._drain_events)

    def _build(self) -> None:
        self.root.title("ApkStart Linux")
        self.root.geometry("1120x760")
        self.root.minsize(900, 620)
        self.root.configure(background=BG)

        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("Noto Sans", 10))
        style.configure("Muted.TLabel", background=BG, foreground=MUTED)
        style.configure("Title.TLabel", background=BG, foreground=TEXT, font=("Noto Sans", 22, "bold"))
        style.configure("Subtitle.TLabel", background=BG, foreground=MUTED, font=("Noto Sans", 10))
        style.configure("PanelTitle.TLabel", background=PANEL, foreground=TEXT, font=("Noto Sans", 11, "bold"))
        style.configure("PanelValue.TLabel", background=PANEL, foreground=ACCENT, font=("Noto Sans", 10))
        style.configure("TButton", font=("Noto Sans", 10), padding=(12, 8), background=PANEL2,
                        foreground=TEXT, borderwidth=0)
        style.map("TButton", background=[("active", "#334155"), ("disabled", "#1f2937")],
                  foreground=[("disabled", "#64748b")])
        style.configure("Accent.TButton", background="#0f766e", foreground="#ecfeff", padding=(14, 9))
        style.map("Accent.TButton", background=[("active", "#115e59")])
        style.configure("Danger.TButton", background="#7f1d1d", foreground="#fee2e2")
        style.map("Danger.TButton", background=[("active", "#991b1b")])
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                        rowheight=34, borderwidth=0, font=("Noto Sans", 10))
        style.configure("Treeview.Heading", background=PANEL2, foreground=TEXT,
                        font=("Noto Sans", 9, "bold"), padding=8, relief="flat")
        style.map("Treeview", background=[("selected", "#115e59")], foreground=[("selected", "#ffffff")])
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background=PANEL, foreground=MUTED, padding=(18, 10))
        style.map("TNotebook.Tab", background=[("selected", PANEL2)], foreground=[("selected", TEXT)])
        style.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=PANEL2, borderwidth=0)

        outer = ttk.Frame(self.root, padding=(26, 22, 26, 18))
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 18))
        title_area = ttk.Frame(header)
        title_area.pack(side="left", fill="x", expand=True)
        ttk.Label(title_area, text="ApkStart Linux", style="Title.TLabel").pack(anchor="w")
        ttk.Label(title_area, text="Android apps, installed and launched from your Linux desktop",
                  style="Subtitle.TLabel").pack(anchor="w", pady=(2, 0))
        self.header_state = ttk.Label(header, text="● Checking runtime", style="Muted.TLabel")
        self.header_state.pack(side="right", anchor="center", padx=(10, 0))

        self.notebook = ttk.Notebook(outer)
        self.notebook.pack(fill="both", expand=True)
        self.apps_tab = ttk.Frame(self.notebook, padding=18)
        self.runtime_tab = ttk.Frame(self.notebook, padding=18)
        self.files_tab = ttk.Frame(self.notebook, padding=18)
        self.notebook.add(self.apps_tab, text="  Applications  ")
        self.notebook.add(self.runtime_tab, text="  Android runtime  ")
        self.notebook.add(self.files_tab, text="  Shared files  ")
        self._build_apps_tab()
        self._build_runtime_tab()
        self._build_files_tab()

        footer = ttk.Frame(outer)
        footer.pack(fill="x", pady=(12, 0))
        self.status_text = tk.StringVar(value="Ready")
        ttk.Label(footer, textvariable=self.status_text, style="Muted.TLabel").pack(side="left")
        ttk.Label(footer, text="v0.1.0 · Linux x86_64 / Android Emulator", style="Muted.TLabel").pack(side="right")

    def _panel(self, parent: ttk.Frame, title: str, value: str, detail: str) -> ttk.Frame:
        panel = ttk.Frame(parent, style="Panel.TFrame", padding=15)
        ttk.Label(panel, text=title, style="PanelTitle.TLabel").pack(anchor="w")
        value_label = ttk.Label(panel, text=value, style="PanelValue.TLabel")
        value_label.pack(anchor="w", pady=(8, 2))
        ttk.Label(panel, text=detail, background=PANEL, foreground=MUTED,
                  font=("Noto Sans", 9)).pack(anchor="w")
        self._status_values[title] = value_label
        return panel

    def _build_apps_tab(self) -> None:
        actions = ttk.Frame(self.apps_tab)
        actions.pack(fill="x", pady=(0, 16))
        ttk.Button(actions, text="＋ Install APK", style="Accent.TButton", command=self.choose_apk).pack(side="left")
        ttk.Button(actions, text="Start Android", command=self.start_android).pack(side="left", padx=(9, 0))
        ttk.Button(actions, text="Refresh", command=self.refresh_apps).pack(side="right")

        cards = ttk.Frame(self.apps_tab)
        cards.pack(fill="x", pady=(0, 18))
        for i, (title, value, detail) in enumerate([
            ("Installed apps", "—", "Apps registered by ApkStart"),
            ("Android device", "Checking…", "The managed emulator"),
            ("Virtualization", "Checking…", "KVM acceleration status"),
        ]):
            panel = self._panel(cards, title, value, detail)
            panel.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 9, 0))
            cards.columnconfigure(i, weight=1)

        section = ttk.Frame(self.apps_tab)
        section.pack(fill="both", expand=True)
        heading = ttk.Frame(section)
        heading.pack(fill="x", pady=(0, 8))
        ttk.Label(heading, text="Your Android applications", font=("Noto Sans", 13, "bold")).pack(side="left")
        ttk.Label(heading, text="Double-click an app to launch", style="Muted.TLabel").pack(side="right")

        table_wrap = ttk.Frame(section, style="Panel.TFrame", padding=1)
        table_wrap.pack(fill="both", expand=True)
        columns = ("label", "package", "version")
        self.app_table = ttk.Treeview(table_wrap, columns=columns, show="headings", selectmode="browse")
        self.app_table.heading("label", text="APPLICATION")
        self.app_table.heading("package", text="PACKAGE ID")
        self.app_table.heading("version", text="VERSION")
        self.app_table.column("label", width=280, anchor="w")
        self.app_table.column("package", width=420, anchor="w")
        self.app_table.column("version", width=130, anchor="w")
        scrollbar = ttk.Scrollbar(table_wrap, orient="vertical", command=self.app_table.yview)
        self.app_table.configure(yscrollcommand=scrollbar.set)
        self.app_table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.app_table.bind("<Double-1>", lambda _event: self.launch_selected())
        self.app_table.bind("<Return>", lambda _event: self.launch_selected())

        bottom = ttk.Frame(self.apps_tab)
        bottom.pack(fill="x", pady=(12, 0))
        ttk.Button(bottom, text="Launch selected", style="Accent.TButton", command=self.launch_selected).pack(side="left")
        ttk.Button(bottom, text="Uninstall selected", style="Danger.TButton", command=self.uninstall_selected).pack(side="left", padx=(9, 0))
        ttk.Label(bottom, text="Each launcher is also added to your desktop application menu.",
                  style="Muted.TLabel").pack(side="right")

    def _build_runtime_tab(self) -> None:
        ttk.Label(self.runtime_tab, text="Android runtime", font=("Noto Sans", 16, "bold")).pack(anchor="w")
        ttk.Label(self.runtime_tab, text="ApkStart uses Google's Android Emulator and ADB installed on this Linux machine.",
                  style="Muted.TLabel").pack(anchor="w", pady=(4, 18))
        panel = ttk.Frame(self.runtime_tab, style="Panel.TFrame", padding=16)
        panel.pack(fill="x")
        for key, label in [
            ("sdk_root", "SDK root"), ("adb", "ADB"), ("emulator", "Emulator"),
            ("aapt", "Build-Tools / aapt"), ("avd", "AVD name"), ("avd_ready", "AVD configured"),
            ("device", "Connected emulator"), ("kvm", "KVM acceleration"), ("session", "Desktop session"),
        ]:
            line = ttk.Frame(panel, style="Panel.TFrame")
            line.pack(fill="x", pady=5)
            ttk.Label(line, text=label, width=23, background=PANEL, foreground=MUTED).pack(side="left")
            value = ttk.Label(line, text="—", background=PANEL, foreground=TEXT)
            value.pack(side="left", fill="x", expand=True)
            self._status_values[key] = value
        actions = ttk.Frame(self.runtime_tab)
        actions.pack(fill="x", pady=(16, 0))
        ttk.Button(actions, text="Start Android", style="Accent.TButton", command=self.start_android).pack(side="left")
        ttk.Button(actions, text="Stop Android", command=self.stop_android).pack(side="left", padx=(9, 0))
        ttk.Button(actions, text="Refresh diagnostics", command=self.refresh_status).pack(side="right")
        instructions = ttk.Frame(self.runtime_tab, style="Panel.TFrame", padding=16)
        instructions.pack(fill="x", pady=(18, 0))
        ttk.Label(instructions, text="First-time setup", style="PanelTitle.TLabel").pack(anchor="w")
        setup_script = Path(__file__).resolve().parent.parent / "setup-android-sdk.sh"
        setup_command = str(setup_script) if setup_script.is_file() else "./setup-android-sdk.sh"
        ttk.Label(instructions,
                  text="1. Install Android command-line tools and Java.\n"
                       f"2. Run: {setup_command}\n"
                       "3. Ensure /dev/kvm is accessible to your user, then Start Android.",
                  background=PANEL, foreground=MUTED, justify="left", wraplength=830).pack(anchor="w", pady=(8, 0))

    def _build_files_tab(self) -> None:
        ttk.Label(self.files_tab, text="Shared files", font=("Noto Sans", 16, "bold")).pack(anchor="w")
        ttk.Label(self.files_tab, text="Exchange files between Linux and Android using ADB.",
                  style="Muted.TLabel").pack(anchor="w", pady=(4, 18))
        panel = ttk.Frame(self.files_tab, style="Panel.TFrame", padding=18)
        panel.pack(fill="x")
        ttk.Label(panel, text="Host folder", style="PanelTitle.TLabel").pack(anchor="w")
        ttk.Label(panel, text=str(shared_dir()), background=PANEL, foreground=ACCENT).pack(anchor="w", pady=(6, 16))
        ttk.Label(panel, text="Android folder", style="PanelTitle.TLabel").pack(anchor="w")
        ttk.Label(panel, text="/sdcard/ApkStartShared", background=PANEL, foreground=ACCENT).pack(anchor="w", pady=(6, 0))
        actions = ttk.Frame(self.files_tab)
        actions.pack(fill="x", pady=(16, 0))
        ttk.Button(actions, text="Open host folder", command=self.open_shared_folder).pack(side="left")
        ttk.Button(actions, text="Send files to Android", style="Accent.TButton", command=self.push_shared).pack(side="left", padx=(9, 0))
        ttk.Button(actions, text="Copy files from Android", command=self.pull_shared).pack(side="left", padx=(9, 0))
        ttk.Label(self.files_tab,
                  text="Sync is manual in this Linux edition. Sending uploads the host folder; copying downloads Android files into it.",
                  style="Muted.TLabel", wraplength=760).pack(anchor="w", pady=(18, 0))
        association = ttk.Frame(self.files_tab, style="Panel.TFrame", padding=16)
        association.pack(fill="x", pady=(24, 0))
        ttk.Label(association, text="Open APK files with ApkStart", style="PanelTitle.TLabel").pack(anchor="w")
        ttk.Label(association, text="Register the .apk file association so double-clicking an APK installs it.",
                  background=PANEL, foreground=MUTED).pack(anchor="w", pady=(5, 12))
        ttk.Button(association, text="Register .apk association", command=self.register_association).pack(anchor="w")

    def _run_task(self, function: Callable[[], Any], on_success: Callable[[Any], None] | None = None,
                  status: str = "Working…") -> None:
        if self._busy:
            return
        self._busy = True
        self.status_text.set(status)
        self.root.configure(cursor="watch")

        def worker() -> None:
            try:
                result = function()
                self.events.put((on_success, result, None))
            except BaseException as exc:  # surface worker-thread failures in the UI
                self.events.put((on_success, None, exc))
        threading.Thread(target=worker, daemon=True).start()

    def _drain_events(self) -> None:
        try:
            while True:
                callback, result, error = self.events.get_nowait()
                self._busy = False
                self.root.configure(cursor="")
                if error is not None:
                    self.status_text.set("Operation failed")
                    messagebox.showerror("ApkStart Linux", str(error), parent=self.root)
                else:
                    self.status_text.set("Ready")
                    if callback:
                        callback(result)
        except queue.Empty:
            pass
        self.root.after(150, self._drain_events)

    def choose_apk(self) -> None:
        filename = filedialog.askopenfilename(
            parent=self.root,
            title="Choose an Android APK",
            filetypes=[("Android APK", "*.apk"), ("All files", "*.*")],
        )
        if not filename:
            return
        self.install_apk_path(filename)

    def install_apk_path(self, filename: str | Path) -> None:
        self._run_task(
            lambda: self.service.install_apk(filename),
            lambda record: self._after_install(record),
            "Inspecting and installing APK…",
        )

    def _after_install(self, record: dict[str, object]) -> None:
        self.refresh_apps()
        self.status_text.set(f"Installed {record.get('label')} · desktop launcher created")
        messagebox.showinfo("APK installed", f"{record.get('label')} was installed.\n\nPackage: {record.get('package')}\n\nA launcher was added to your applications menu.", parent=self.root)

    def refresh_apps(self) -> None:
        for item in self.app_table.get_children():
            self.app_table.delete(item)
        for record in self.service.installed_apps():
            package = str(record.get("package", ""))
            self.app_table.insert("", "end", iid=package,
                                  values=(record.get("label", package), package,
                                          record.get("version_name") or record.get("version_code") or "—"))
        self._status_values["Installed apps"].configure(text=str(len(self.service.installed_apps())))

    def _selected_package(self) -> str | None:
        selection = self.app_table.selection()
        return selection[0] if selection else None

    def launch_selected(self) -> None:
        package = self._selected_package()
        if not package:
            messagebox.showinfo("Select an application", "Choose an installed application first.", parent=self.root)
            return
        record = self.service.store.get(package) or {}
        label = str(record.get("label") or package)
        self._run_task(lambda: self.service.launch(package),
                       lambda _result: self.status_text.set(f"Launched {label} in Android Emulator"),
                       f"Launching {label}…")

    def uninstall_selected(self) -> None:
        package = self._selected_package()
        if not package:
            messagebox.showinfo("Select an application", "Choose an installed application first.", parent=self.root)
            return
        record = self.service.store.get(package) or {}
        label = str(record.get("label") or package)
        if not messagebox.askyesno("Uninstall Android app", f"Uninstall {label} from the Android runtime?", parent=self.root):
            return
        def done(_result: Any) -> None:
            self.refresh_apps()
            self.status_text.set(f"Uninstalled {label}")
        self._run_task(lambda: self.service.uninstall(package), done, f"Uninstalling {label}…")

    def start_android(self) -> None:
        self._run_task(lambda: self.service.runtime.ensure_device(),
                       lambda serial: (self.status_text.set(f"Android ready · {serial}"), self.refresh_status()),
                       "Starting Android…")

    def stop_android(self) -> None:
        self._run_task(lambda: self.service.runtime.stop(),
                       lambda _result: (self.status_text.set("Android stopped"), self.refresh_status()),
                       "Stopping Android…")

    def refresh_status(self) -> None:
        try:
            data = self.service.runtime.status()
            self.header_state.configure(text=f"● Android {data['device']}")
            mapping = {
                "Android device": data["device"],
                "Virtualization": data["kvm"],
                "sdk_root": data["sdk_root"], "adb": data["adb"], "emulator": data["emulator"],
                "aapt": data["aapt"], "avd": data["avd"],
                "avd_ready": "Yes" if data["avd_ready"] else "No — run setup-android-sdk.sh",
                "device": data["device"], "kvm": data["kvm"], "session": data["session"],
            }
            for key, value in mapping.items():
                if key in self._status_values:
                    self._status_values[key].configure(text=str(value))
            if data["device"] == "Stopped":
                self.header_state.configure(text="● Android stopped")
        except Exception as exc:
            self.header_state.configure(text="● Runtime check failed")
            self.status_text.set(str(exc))

    def open_shared_folder(self) -> None:
        path = shared_dir()
        opener = shutil_which("xdg-open")
        if opener:
            try:
                subprocess.Popen([opener, str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 start_new_session=True)
            except OSError as exc:
                messagebox.showerror("Could not open folder", str(exc), parent=self.root)
        else:
            messagebox.showinfo("Shared folder", str(path), parent=self.root)

    def push_shared(self) -> None:
        self._run_task(lambda: self.service.runtime.push_shared(),
                       lambda path: self.status_text.set(f"Host files sent from {path}"),
                       "Sending files to Android…")

    def pull_shared(self) -> None:
        self._run_task(lambda: self.service.runtime.pull_shared(),
                       lambda path: self.status_text.set(f"Android files copied into {path}"),
                       "Copying files from Android…")

    def register_association(self) -> None:
        try:
            self.service.desktop.register_apk_association()
            messagebox.showinfo("APK association", "ApkStart is now the default handler for .apk files (where supported by your desktop environment).",
                                parent=self.root)
        except Exception as exc:
            messagebox.showerror("APK association failed", str(exc), parent=self.root)


def shutil_which(command: str) -> str | None:
    import shutil
    return shutil.which(command)


def run_gui(initial_apk: str | None = None) -> int:
    root = tk.Tk()
    window = ApkStartWindow(root)
    if initial_apk:
        root.after(300, lambda: window.install_apk_path(initial_apk))
    root.mainloop()
    return 0
