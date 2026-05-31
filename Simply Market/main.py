"""Punto de entrada para Simply Market."""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

BASE_DIR = Path(__file__).resolve().parent
REQUIREMENTS_FILE = BASE_DIR / "requirements.txt"


def ensure_requirements() -> None:
	if getattr(sys, "frozen", False):
		return
	if not REQUIREMENTS_FILE.exists():
		return
	required_packages: list[str] = []
	for line in REQUIREMENTS_FILE.read_text(encoding="utf-8").splitlines():
		line = line.split("#", 1)[0].strip()
		if not line:
			continue
		required_packages.append(line)

	missing: list[str] = []
	for requirement in required_packages:
		package_name = (
			requirement.split("==")[0]
			.split(">=")[0]
			.split("<=")[0]
			.split("~=")[0]
			.split("!=")[0]
			.split(">")[0]
			.split("<")[0]
			.strip()
		)
		if "[" in package_name:
			package_name = package_name.split("[", 1)[0]
		module_name = PACKAGE_IMPORT_OVERRIDES.get(package_name.lower(), package_name.replace("-", "_"))
		try:
			importlib.import_module(module_name)
		except ImportError:
			missing.append(requirement)

	if not missing:
		return

	subprocess.run([sys.executable, "-m", "pip", "install", *missing], check=False)


PACKAGE_IMPORT_OVERRIDES = {
	"sv-ttk": "sv_ttk",
	"pyinstaller": "PyInstaller",
}


ensure_requirements()

import sv_ttk

import db_manager
from ui_manager import LoginWindow, MainWindow

APP_TITLE = "Simply Market"
WINDOW_SIZE = "1400x900"
ICON_RELATIVE_PATH = ("assets", "imagenes", "SimplyMarket.png")
BASE_COLOR = "#eef5ff"
LABEL_BG = "#f8fbff"
ACCENT_COLOR = "#000000"
ACCENT_DARK = "#000000"
TAB_INACTIVE = "#dbe6ff"
FOCUSLESS_STYLES = (
	"TButton",
	"TNotebook",
	"TNotebook.Tab",
	"TCombobox",
	"TEntry",
	"Treeview",
	"TCheckbutton",
	"TRadiobutton",
)


def main() -> None:
	db_manager.init_db()

	root = tk.Tk()
	root.title(APP_TITLE)
	root.geometry(WINDOW_SIZE)
	root.minsize(1024, 640)
	_set_app_icon(root)

	sv_ttk.set_theme("light")
	apply_branding(root)

	main_view: MainWindow | None = None

	def close_application() -> None:
		root.destroy()

	def handle_login(username: str, password: str) -> None:
		nonlocal main_view
		user = db_manager.authenticate_user(username, password)
		if not user:
			messagebox.showerror("Acceso denegado", "Usuario o contraseña incorrectos.", parent=root)
			return
		login_view.pack_forget()
		main_view = MainWindow(root, db_module=db_manager, user=user)

	login_view = LoginWindow(
		root,
		on_login=handle_login,
		on_exit=close_application,
	)
	login_view.pack(fill="both", expand=True)

	root.mainloop()


def apply_branding(root: tk.Tk) -> None:
	style = ttk.Style(root)
	_disable_focus_outline(root, style)
	root.configure(bg=BASE_COLOR)
	style.configure("TFrame", background=BASE_COLOR)
	style.configure("TLabel", background=LABEL_BG, foreground=ACCENT_DARK)
	style.configure("TLabelframe", background=BASE_COLOR)
	style.configure("TLabelframe.Label", background=LABEL_BG, foreground=ACCENT_DARK)
	style.configure("Brand.TNotebook", background=BASE_COLOR, borderwidth=0, relief="flat")
	style.configure(
		"Brand.TNotebook.Tab",
		background=TAB_INACTIVE,
		foreground=ACCENT_DARK,
		padding=(18, 10),
	)
	style.map(
		"Brand.TNotebook.Tab",
		background=[("selected", ACCENT_COLOR)],
		foreground=[("selected", "#111111")],
	)
	style.configure(
		"Base.TLabel",
		background=LABEL_BG,
		foreground="#111111",
	)
	style.configure(
		"Accent.TFrame",
		background="#f8fbff",
	)


def _disable_focus_outline(root: tk.Tk, style: ttk.Style) -> None:
	root.option_add("*highlightThickness", 0)
	root.option_add("*HighlightThickness", 0)
	root.option_add("*highlightColor", BASE_COLOR)
	root.option_add("*highlightBackground", BASE_COLOR)
	for style_name in FOCUSLESS_STYLES:
		style.configure(style_name, focuscolor=BASE_COLOR, focusthickness=0)
		style.map(style_name, focuscolor=[("focus", BASE_COLOR)])


def get_asset_path(*parts: str) -> Path:
	base_path = Path(getattr(sys, "_MEIPASS", BASE_DIR))
	return base_path.joinpath(*parts)


def _set_app_icon(root: tk.Tk) -> None:
	icon_path = get_asset_path(*ICON_RELATIVE_PATH)
	if not icon_path.exists():
		return
	try:
		icon_image = tk.PhotoImage(file=str(icon_path))
	except tk.TclError:
		return
	root.iconphoto(True, icon_image)
	root._icon_image = icon_image  # type: ignore[attr-defined]


if __name__ == "__main__":
	main()
