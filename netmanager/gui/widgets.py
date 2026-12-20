# SPDX-License-Identifier: LicenseRef-AllRightsReserved
# © 2026 3spC0d3x · GHOST//IDE
"""Widgets propios: gráfica de tráfico y diálogos con el estilo de la app."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from ..estilos import Estilo
from ..red import formatear_velocidad
from .tema import Fuentes, caja_texto, escribir, mezclar


class GraficaTrafico(tk.Canvas):
    """Dos líneas (bajada y subida) de los últimos N segundos, con escala automática."""

    def __init__(self, padre, e: Estilo, f: Fuentes, **kw):
        super().__init__(padre, bg=e["panel"], highlightthickness=1, highlightbackground=e["linea"],
                         height=220, **kw)
        self.e, self.f = e, f
        self.datos: list[tuple[float, float]] = []
        self.bind("<Configure>", lambda _ev: self.dibujar())

    def poner(self, datos) -> None:
        self.datos = list(datos)
        self.dibujar()

    def dibujar(self) -> None:
        e = self.e
        self.delete("all")
        ancho, alto = self.winfo_width(), self.winfo_height()
        if ancho < 50 or alto < 50:
            return
        maximo = max([max(b, s) for b, s in self.datos] + [1.0])
        escala = _escala_bonita(maximo)
        fuente = tkfont.Font(font=self.f.mono_peque)
        ancho_eje = max(fuente.measure(formatear_velocidad(escala * i / 4)) for i in range(5))
        izq, der, arr, aba = ancho_eje + 18, 12, 14, 30
        w, h = ancho - izq - der, alto - arr - aba
        if e.scanlines:
            tenue = mezclar(e["panel"], e["fondo"], 0.6)
            for y in range(0, alto, 3):
                self.create_line(0, y, ancho, y, fill=tenue)
        for i in range(5):
            y = arr + h * i / 4
            self.create_line(izq, y, izq + w, y, fill=e["linea"], dash=(2, 4) if i not in (0, 4) else ())
            valor = escala * (4 - i) / 4
            self.create_text(izq - 8, y, text=formatear_velocidad(valor), anchor="e", fill=e["tenue"],
                             font=self.f.mono_peque)
        self.create_text(izq, alto - 14, text="-60 s", anchor="w", fill=e["tenue"], font=self.f.mono_peque)
        self.create_text(izq + w, alto - 14, text="ahora", anchor="e", fill=e["tenue"], font=self.f.mono_peque)
        n = len(self.datos)
        if n < 2:
            return
        for indice, color in ((0, e["acento"]), (1, e["acento2"])):
            puntos = []
            for i, par in enumerate(self.datos):
                puntos += [izq + w * i / (n - 1), arr + h * (1 - min(par[indice] / escala, 1))]
            relleno = [izq, arr + h, *puntos, izq + w, arr + h]
            self.create_polygon(relleno, fill=mezclar(e["panel"], color, 0.12), outline="")
            self.create_line(puntos, fill=color, width=2, smooth=False)


def _escala_bonita(valor: float) -> float:
    """Redondea el máximo hacia arriba a 1, 2 o 5 × 10^n (en bytes/s) para un eje legible."""
    bits = valor * 8
    paso = 1000.0
    while paso * 10 <= bits:
        paso *= 10
    for m in (1, 2, 5, 10):
        if bits <= paso * m:
            return paso * m / 8
    return paso * 10 / 8  # pragma: no cover


class Dialogo(tk.Toplevel):
    """Ventana modal con el estilo actual. `preguntar` devuelve True/False."""

    def __init__(self, padre, e: Estilo, f: Fuentes, titulo: str, texto: str, detalle: str = "",
                 botones=(("Aceptar", True, "Acento.TButton"),), tono: str = "acento"):
        super().__init__(padre)
        self.resultado = None
        self.title(titulo)
        self.configure(bg=e["fondo"])
        self.transient(padre)
        self.resizable(True, bool(detalle))
        marco = ttk.Frame(self, padding=20)
        marco.pack(fill="both", expand=True)
        color = {"peligro": e["peligro"], "aviso": e["aviso"], "ok": e["ok"]}.get(tono, e["acento"])
        tk.Frame(marco, bg=color, height=3).pack(fill="x", pady=(0, 14))
        ttk.Label(marco, text=titulo, style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(marco, text=texto, wraplength=520, justify="left").pack(anchor="w", pady=(8, 10))
        if detalle:
            caja = caja_texto(marco, e, f, height=min(14, detalle.count("\n") + 2), width=78)
            escribir(caja, detalle)
            caja.pack(fill="both", expand=True, pady=(0, 12))
        fila = ttk.Frame(marco)
        fila.pack(anchor="e")
        primero = None
        for texto_boton, valor, estilo in botones:
            b = ttk.Button(fila, text=texto_boton, style=estilo, command=lambda v=valor: self._cerrar(v))
            b.pack(side="left", padx=(8, 0))
            primero = primero or b
        self.bind("<Escape>", lambda _e: self._cerrar(None))
        self.protocol("WM_DELETE_WINDOW", lambda: self._cerrar(None))
        self.update_idletasks()
        x = padre.winfo_rootx() + (padre.winfo_width() - self.winfo_width()) // 2
        y = padre.winfo_rooty() + (padre.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        if primero:
            primero.focus_set()
        self.grab_set()
        self.wait_window()

    def _cerrar(self, valor) -> None:
        self.resultado = valor
        self.grab_release()
        self.destroy()


def preguntar(padre, e, f, titulo, texto, detalle="", si="Aplicar", no="Cancelar", tono="aviso") -> bool:
    d = Dialogo(padre, e, f, titulo, texto, detalle,
                botones=((no, False, "TButton"), (si, True, "Acento.TButton")), tono=tono)
    return d.resultado is True


def avisar(padre, e, f, titulo, texto, detalle="", tono="acento") -> None:
    Dialogo(padre, e, f, titulo, texto, detalle, tono=tono)
