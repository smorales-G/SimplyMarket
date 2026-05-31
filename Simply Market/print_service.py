"""Utilidades para generar e imprimir tickets utilizando el SO."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent
TICKETS_DIR = BASE_DIR / "tickets"


def print_ticket(contenido: str, prefix: str = "ticket") -> Path:
	"""Guarda el ticket en disco y solicita su impresion al SO."""
	TICKETS_DIR.mkdir(parents=True, exist_ok=True)
	timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
	file_path = TICKETS_DIR / f"{prefix}_{timestamp}.txt"
	file_path.write_text(contenido, encoding="utf-8")

	_sent_to_printer(file_path)
	return file_path


def _sent_to_printer(file_path: Path) -> None:
	try:
		if os.name == "nt":
			os.startfile(file_path, "print")  # type: ignore[attr-defined]
			return
		command = _detect_print_command()
		if command:
			subprocess.Popen([command, str(file_path)])
	except Exception as exc:  # noqa: BLE001
		print(f"[print_service] No se pudo imprimir '{file_path.name}': {exc}")


def _detect_print_command() -> Optional[str]:
	for cmd in ("lp", "lpr"):
		if shutil.which(cmd):
			return cmd
	if platform.system().lower().startswith("darwin"):
		return shutil.which("lp")
	return None
