# SPDX-License-Identifier: LicenseRef-AllRightsReserved
# © 2026 3spC0d3x · GHOST//IDE
"""Estilos seleccionables, compatibles con la carpeta común de estilos (`_estilos`).

Orden de búsqueda (el primero que tenga estilos válidos gana):
  1. La carpeta indicada en la variable de entorno GHOST_ESTILOS.
  2. `../_estilos` junto a la carpeta de la app (p. ej. Y:\\Apps\\_estilos si la app está en
     Y:\\Apps\\NetworkManager). Así los estilos nuevos aparecen solos.
  3. La copia `estilos/` que viene con la app.

Formato: `lista.json` = {"porDefecto": "ghost", "estilos": [{"id", "nombre", "tokens": {...}}]}
o un JSON suelto por estilo en `estilos/*.json`. Los estilos con claves desconocidas, colores
mal escritos o tokens que faltan se ignoran; si el estilo elegido ya no existe se usa el de
por defecto.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

COLORES = ("fondo", "panel", "panel2", "texto", "tenue", "linea", "linea2", "acento", "acento2",
           "sobre-acento", "peligro", "ok", "aviso")
OTROS = ("fuente", "mono", "radio", "scanlines")
CLAVES = frozenset(COLORES + OTROS)
OPCIONALES = frozenset({"sobre-acento", "radio", "scanlines"})
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")

CARPETA_APP = Path(__file__).resolve().parent.parent
CARPETA_INCLUIDA = CARPETA_APP / "estilos"


@dataclass(frozen=True)
class Estilo:
    id: str
    nombre: str
    tokens: dict
    oscuro: bool = True
    descripcion: str = ""

    def __getitem__(self, clave: str) -> str:
        return self.tokens[clave]

    @property
    def sobre_acento(self) -> str:
        return self.tokens.get("sobre-acento") or self.tokens["fondo"]

    @property
    def scanlines(self) -> bool:
        return str(self.tokens.get("scanlines", "0")).strip() == "1"


def estilo_desde_dict(d: dict) -> Estilo | None:
    """Convierte un objeto del JSON en Estilo, o None si no cumple el contrato."""
    if not isinstance(d, dict):
        return None
    ident, tokens = d.get("id"), d.get("tokens")
    if not isinstance(ident, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,31}", ident):
        return None
    if not isinstance(tokens, dict) or set(tokens) - CLAVES or (CLAVES - OPCIONALES) - set(tokens):
        return None
    if not all(isinstance(v, str) for v in tokens.values()):
        return None
    if not all(_HEX.match(tokens[c]) for c in COLORES if c in tokens):
        return None
    nombre = d.get("nombre") if isinstance(d.get("nombre"), str) else ident
    return Estilo(id=ident, nombre=nombre, tokens=dict(tokens), oscuro=bool(d.get("oscuro", True)),
                  descripcion=str(d.get("descripcion", "")))


def _leer_json(ruta: Path):
    try:
        return json.loads(ruta.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def cargar_carpeta(carpeta: Path) -> tuple[dict[str, Estilo], str]:
    """Estilos válidos de una carpeta y el id por defecto que declara."""
    carpeta = Path(carpeta)
    estilos: dict[str, Estilo] = {}
    por_defecto = "ghost"
    lista = _leer_json(carpeta / "lista.json")
    if isinstance(lista, dict):
        if isinstance(lista.get("porDefecto"), str):
            por_defecto = lista["porDefecto"]
        for d in lista.get("estilos") or []:
            e = estilo_desde_dict(d)
            if e:
                estilos.setdefault(e.id, e)
    for sub in (carpeta / "estilos", carpeta):
        if not sub.is_dir():
            continue
        for ruta in sorted(sub.glob("*.json")):
            if ruta.name == "lista.json":
                continue
            e = estilo_desde_dict(_leer_json(ruta))
            if e:
                estilos.setdefault(e.id, e)
    return estilos, por_defecto


def carpetas_candidatas() -> list[Path]:
    candidatas = []
    if os.environ.get("GHOST_ESTILOS"):
        candidatas.append(Path(os.environ["GHOST_ESTILOS"]))
    candidatas += [CARPETA_APP.parent / "_estilos", CARPETA_INCLUIDA]
    return candidatas


def cargar_estilos(carpetas: list[Path] | None = None) -> tuple[dict[str, Estilo], str, Path | None]:
    """Devuelve (estilos, id_por_defecto, carpeta_usada). Nunca falla: hay un estilo de emergencia."""
    for carpeta in carpetas if carpetas is not None else carpetas_candidatas():
        estilos, por_defecto = cargar_carpeta(carpeta)
        if estilos:
            if por_defecto not in estilos:
                por_defecto = "ghost" if "ghost" in estilos else next(iter(estilos))
            return estilos, por_defecto, Path(carpeta)
    return {EMERGENCIA.id: EMERGENCIA}, EMERGENCIA.id, None


def elegir(estilos: dict[str, Estilo], id_guardado: str | None, por_defecto: str) -> Estilo:
    if id_guardado and id_guardado in estilos:
        return estilos[id_guardado]
    return estilos.get(por_defecto) or next(iter(estilos.values()))


def familias_css(lista_css: str) -> list[str]:
    """'"JetBrains Mono", Consolas, monospace' -> ['JetBrains Mono', 'Consolas', 'monospace']."""
    return [f.strip().strip("\"'").strip() for f in (lista_css or "").split(",") if f.strip().strip("\"'")]


_GENERICAS = {
    "monospace": ("Cascadia Mono", "Consolas", "DejaVu Sans Mono", "Courier New", "TkFixedFont"),
    "sans-serif": ("Segoe UI", "DejaVu Sans", "Arial", "TkDefaultFont"),
    "system-ui": ("Segoe UI", "DejaVu Sans", "TkDefaultFont"),
    "serif": ("Georgia", "Times New Roman", "TkDefaultFont"),
}


def elegir_fuente(lista_css: str, disponibles, generica: str = "TkDefaultFont") -> str:
    """Primera fuente de la lista CSS que exista en el sistema (sin distinguir mayúsculas)."""
    instaladas = {f.lower(): f for f in disponibles}
    for familia in familias_css(lista_css):
        if familia.lower() in instaladas:
            return instaladas[familia.lower()]
        for alternativa in _GENERICAS.get(familia.lower(), ()):
            if alternativa.startswith("Tk") or alternativa.lower() in instaladas:
                return instaladas.get(alternativa.lower(), alternativa)
    return generica


EMERGENCIA = Estilo(
    id="ghost", nombre="GHOST//IDE", oscuro=True,
    tokens={
        "fondo": "#030509", "panel": "#0a0c12", "panel2": "#10131b", "texto": "#e3e7ef",
        "tenue": "#8a93a6", "linea": "#3b1019", "linea2": "#5a1724", "acento": "#55f6ff",
        "acento2": "#ff405c", "sobre-acento": "#030509", "peligro": "#ff405c", "ok": "#4dff9a",
        "aviso": "#f5e642", "fuente": '"JetBrains Mono", "Cascadia Mono", Consolas, monospace',
        "mono": '"JetBrains Mono", "Cascadia Mono", Consolas, monospace', "radio": "4px",
        "scanlines": "1",
    },
)
