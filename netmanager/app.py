# SPDX-License-Identifier: LicenseRef-AllRightsReserved
# © 2026 3spC0d3x · GHOST//IDE
"""Punto de entrada: ventana por defecto; --listar / --json para usarlo desde consola o scripts."""

from __future__ import annotations

import argparse
import json
import sys

from . import APP_NOMBRE, __version__


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="network_manager", description=f"{APP_NOMBRE} {__version__}")
    p.add_argument("--version", action="version", version=f"{APP_NOMBRE} {__version__}")
    p.add_argument("--listar", action="store_true", help="muestra los adaptadores y sale")
    p.add_argument("--json", action="store_true", help="con --listar: salida en JSON")
    p.add_argument("--todos", action="store_true", help="con --listar: incluye adaptadores virtuales")
    return p


def listar(como_json: bool, todos: bool) -> int:
    from . import windows
    from .red import listar_adaptadores

    adaptadores = [a for a in listar_adaptadores(windows.leer_configuracion_ip()) if todos or not a.virtual]
    if como_json:
        print(json.dumps([a.a_dict() for a in adaptadores], ensure_ascii=False, indent=2))
        return 0
    for a in adaptadores:
        estado = "activo " if a.activo else "apagado"
        print(f"{estado}  {a.nombre:<32} {a.ip_principal or '-':<16} router {a.puerta_enlace or '-':<15} "
              f"dns {', '.join(a.dns) or '-'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.listar:
        return listar(args.json, args.todos)
    try:
        from .gui.ventana import main as abrir
    except ImportError as e:  # Python sin tkinter
        print(f"No se puede abrir la ventana: {e}. Instala Python desde python.org (incluye tkinter).",
              file=sys.stderr)
        return 1
    abrir()
    return 0
