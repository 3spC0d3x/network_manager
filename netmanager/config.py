# SPDX-License-Identifier: LicenseRef-AllRightsReserved
# © 2026 3spC0d3x · GHOST//IDE
"""Dónde guarda la app sus datos y ajustes (fuera de la carpeta del programa)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def carpeta_datos() -> Path:
    """%APPDATA%\\NetworkManager en Windows; ~/.config/network_manager en el resto.

    Se puede cambiar con la variable de entorno NETMANAGER_DATOS (útil para pruebas o portable).
    """
    if os.environ.get("NETMANAGER_DATOS"):
        return Path(os.environ["NETMANAGER_DATOS"])
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        return Path(os.environ["APPDATA"]) / "NetworkManager"
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "network_manager"


class Ajustes:
    """Ajustes pequeños (estilo elegido, última sección...). Si el archivo falla, se empieza limpio."""

    def __init__(self, ruta: Path | None = None):
        self.ruta = Path(ruta) if ruta else carpeta_datos() / "ajustes.json"
        self.datos: dict = {}
        try:
            datos = json.loads(self.ruta.read_text(encoding="utf-8"))
            if isinstance(datos, dict):
                self.datos = datos
        except (OSError, ValueError):
            pass  # Sin archivo o dañado: se empieza con ajustes por defecto.

    def get(self, clave: str, defecto=None):
        return self.datos.get(clave, defecto)

    def set(self, clave: str, valor) -> None:
        self.datos[clave] = valor
        try:
            self.ruta.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.ruta.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.datos, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, self.ruta)
        except OSError:
            pass  # Un ajuste que no se guarda no debe romper la app.
