#!/usr/bin/env python3
"""Pathpointer — add folders or files to Windows PATH persistently."""

import ctypes
import os
import sys
import tkinter as tk
import winreg
from ctypes import wintypes
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

SCOPE_USER = "User"
SCOPE_SYSTEM = "Machine"

_REG = {
    SCOPE_USER: (winreg.HKEY_CURRENT_USER, r"Environment"),
    SCOPE_SYSTEM: (
        winreg.HKEY_LOCAL_MACHINE,
        r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
    ),
}


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def broadcast_environment_change() -> None:
    result = wintypes.DWORD()
    ctypes.windll.user32.SendMessageTimeoutW(
        0xFFFF, 0x001A, 0, "Environment", 0x0002, 5000, ctypes.byref(result)
    )


def get_path_entries(scope: str) -> list[str]:
    root, subkey = _REG[scope]
    with winreg.OpenKey(root, subkey) as key:
        raw, _ = winreg.QueryValueEx(key, "Path")
    if not raw:
        return []
    return [
        cleaned
        for part in raw.split(os.pathsep)
        if (cleaned := part.strip().strip('"'))
    ]


def set_path_entries(scope: str, entries: list[str]) -> None:
    if scope == SCOPE_SYSTEM and not is_admin():
        raise PermissionError(
            "Administrator privileges are required to modify the system PATH."
        )
    root, subkey = _REG[scope]
    with winreg.OpenKey(root, subkey, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(
            key, "Path", 0, winreg.REG_EXPAND_SZ, os.pathsep.join(entries)
        )
    broadcast_environment_change()


def normalize_path(path: str) -> str:
    return str(Path(path).resolve())


def path_for_selection(path: str) -> str:
    p = Path(path)
    return normalize_path(str(p.parent if p.is_file() else p))


def paths_equal(a: str, b: str) -> bool:
    try:
        return Path(a).resolve() == Path(b).resolve()
    except OSError:
        return os.path.normcase(os.path.normpath(a)) == os.path.normcase(
            os.path.normpath(b)
        )


def resource_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent


def asset_path(name: str) -> Path:
    return resource_root() / "assets" / name


def load_logo_image(size: int = 48) -> tk.PhotoImage | None:
    for name in ("pathpointer-logo.png", "pathpointer.ico"):
        path = asset_path(name)
        if not path.exists():
            continue
        photo = tk.PhotoImage(file=str(path))
        if photo.width() > size:
            factor = max(1, round(photo.width() / size))
            photo = photo.subsample(factor, factor)
        return photo
    return None


def set_window_icon(window: tk.Tk | tk.Toplevel) -> None:
    logo = load_logo_image(32)
    if logo is not None:
        window.iconphoto(True, logo)
        window._logo_ref = logo  # type: ignore[attr-defined]
    ico = asset_path("pathpointer.ico")
    if ico.exists():
        try:
            window.iconbitmap(default=str(ico))
        except tk.TclError:
            pass


def relaunch_as_admin() -> None:
    params = "" if getattr(sys, "frozen", False) else f'"{Path(__file__).resolve()}"'
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, params, None, 1
    )


class PathpointerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Pathpointer")
        self.minsize(640, 480)
        self.geometry("760x520")
        self._logo_ref: tk.PhotoImage | None = None
        self._configure_style()
        set_window_icon(self)
        self._build_ui()
        self._refresh_list()

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        theme = next(
            (t for t in ("vista", "clam") if t in style.theme_names()), None
        )
        if theme:
            style.theme_use(theme)
        style.configure("Title.TLabel", font=("Segoe UI", 14, "bold"))
        style.configure("Hint.TLabel", font=("Segoe UI", 9), foreground="#555555")

    def _build_ui(self) -> None:
        outer = ttk.Frame(self, padding=16)
        outer.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(outer)
        header.pack(fill=tk.X, pady=(0, 12))
        title_row = ttk.Frame(header)
        title_row.pack(fill=tk.X)

        self._logo_ref = load_logo_image(44)
        if self._logo_ref is not None:
            ttk.Label(title_row, image=self._logo_ref).pack(side=tk.LEFT, padx=(0, 12))

        title_text = ttk.Frame(title_row)
        title_text.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(title_text, text="Pathpointer", style="Title.TLabel").pack(
            anchor=tk.W
        )
        ttk.Label(
            title_text,
            text="Add folders or files to your Windows PATH permanently.",
            style="Hint.TLabel",
        ).pack(anchor=tk.W, pady=(4, 0))

        scope_row = ttk.Frame(outer)
        scope_row.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(scope_row, text="Apply to:").pack(side=tk.LEFT)
        self.scope_var = tk.StringVar(value=SCOPE_USER)
        for text, value in (
            ("User PATH (current account)", SCOPE_USER),
            ("System PATH (all users, requires admin)", SCOPE_SYSTEM),
        ):
            ttk.Radiobutton(
                scope_row,
                text=text,
                variable=self.scope_var,
                value=value,
                command=self._refresh_list,
            ).pack(side=tk.LEFT, padx=(12, 0))

        self.admin_label = ttk.Label(
            scope_row,
            text="Running as administrator" if is_admin() else "Not elevated",
            style="Hint.TLabel",
        )
        self.admin_label.pack(side=tk.RIGHT)

        list_frame = ttk.LabelFrame(outer, text="Current PATH entries", padding=8)
        list_frame.pack(fill=tk.BOTH, expand=True)
        list_container = ttk.Frame(list_frame)
        list_container.pack(fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(list_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.path_list = tk.Listbox(
            list_container,
            font=("Consolas", 10),
            selectmode=tk.EXTENDED,
            activestyle="none",
            yscrollcommand=scrollbar.set,
            relief=tk.FLAT,
            highlightthickness=1,
        )
        self.path_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.path_list.yview)

        self.status_var = tk.StringVar()
        ttk.Label(outer, textvariable=self.status_var, style="Hint.TLabel").pack(
            anchor=tk.W, pady=(8, 0)
        )

        btn_row = ttk.Frame(outer)
        btn_row.pack(fill=tk.X, pady=(12, 0))
        for text, cmd, padx in (
            ("Add Folder…", self._add_folder, 0),
            ("Add File…", self._add_file, 8),
            ("Remove Selected", self._remove_selected, 8),
            ("Refresh", self._refresh_list, 8),
        ):
            ttk.Button(btn_row, text=text, command=cmd).pack(
                side=tk.LEFT, padx=(padx, 0)
            )
        ttk.Button(btn_row, text="Close", command=self.destroy).pack(side=tk.RIGHT)

        ttk.Label(
            outer,
            text="Tip: selecting a file adds its parent folder to PATH.",
            style="Hint.TLabel",
        ).pack(anchor=tk.W, pady=(10, 0))

    def _scope(self) -> str:
        return self.scope_var.get()

    def _scope_label(self) -> str:
        return "user" if self._scope() == SCOPE_USER else "system"

    def _elevate_if_needed(self) -> bool:
        if self._scope() != SCOPE_SYSTEM or is_admin():
            return True
        if messagebox.askyesno(
            "Administrator required",
            "Modifying the system PATH requires administrator privileges.\n\n"
            "Restart Pathpointer as administrator?",
        ):
            relaunch_as_admin()
            self.destroy()
        return False

    def _handle_write_error(self, exc: BaseException) -> bool:
        if isinstance(exc, PermissionError):
            if messagebox.askyesno(
                "Administrator required",
                "Could not write to the system PATH.\n\n"
                "Restart Pathpointer as administrator?",
            ):
                relaunch_as_admin()
                self.destroy()
            return True
        if isinstance(exc, OSError):
            messagebox.showerror("Error", f"Could not update PATH:\n{exc}")
            return True
        return False

    def _refresh_list(self) -> None:
        self.path_list.delete(0, tk.END)
        try:
            entries = get_path_entries(self._scope())
        except OSError as exc:
            messagebox.showerror("Error", f"Could not read PATH:\n{exc}")
            return
        for entry in entries:
            self.path_list.insert(tk.END, entry)
        self.status_var.set(f"{len(entries)} entries in {self._scope_label()} PATH")

    def _add_path(self, raw_path: str, label: str) -> None:
        if not raw_path:
            return
        try:
            directory = path_for_selection(raw_path)
        except OSError as exc:
            messagebox.showerror("Invalid path", str(exc))
            return
        if not Path(directory).is_dir():
            messagebox.showerror(
                "Invalid path", f"Directory does not exist:\n{directory}"
            )
            return
        if not self._elevate_if_needed():
            return
        try:
            entries = get_path_entries(self._scope())
        except OSError as exc:
            messagebox.showerror("Error", f"Could not read PATH:\n{exc}")
            return
        if any(paths_equal(directory, existing) for existing in entries):
            messagebox.showinfo(
                "Already in PATH",
                f"This location is already in the {self._scope_label()} PATH:\n{directory}",
            )
            return
        try:
            set_path_entries(self._scope(), entries + [directory])
        except (PermissionError, OSError) as exc:
            if not self._handle_write_error(exc):
                raise
            return
        self._refresh_list()
        self.status_var.set(f"Added {label}: {directory}")
        messagebox.showinfo(
            "PATH updated",
            f"Added to {self._scope_label()} PATH:\n{directory}\n\n"
            "New terminals and apps will see the change. "
            "Restart already-open programs if needed.",
        )

    def _add_folder(self) -> None:
        self._add_path(filedialog.askdirectory(title="Select folder to add to PATH"), "folder")

    def _add_file(self) -> None:
        file_path = filedialog.askopenfilename(title="Select file to add to PATH")
        if not file_path:
            return
        parent = path_for_selection(file_path)
        if messagebox.askyesno(
            "Add parent folder",
            f"Files are not added directly to PATH.\n\n"
            f"Add the parent folder instead?\n{parent}",
        ):
            self._add_path(file_path, "file parent folder")

    def _remove_selected(self) -> None:
        selection = self.path_list.curselection()
        if not selection:
            messagebox.showinfo("Nothing selected", "Select one or more entries to remove.")
            return
        if not self._elevate_if_needed():
            return
        to_remove = {self.path_list.get(i) for i in selection}
        noun = "entry" if len(to_remove) == 1 else "entries"
        if not messagebox.askyesno(
            "Confirm removal",
            f"Remove {len(to_remove)} {noun} from the {self._scope_label()} PATH?",
        ):
            return
        try:
            entries = get_path_entries(self._scope())
            set_path_entries(self._scope(), [e for e in entries if e not in to_remove])
        except (PermissionError, OSError) as exc:
            if not self._handle_write_error(exc):
                raise
            return
        self._refresh_list()
        self.status_var.set(f"Removed {len(to_remove)} {noun}")


def main() -> None:
    PathpointerApp().mainloop()


if __name__ == "__main__":
    main()