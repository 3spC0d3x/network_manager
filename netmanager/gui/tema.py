# SPDX-License-Identifier: LicenseRef-AllRightsReserved
# © 2026 3spC0d3x · GHOST//IDE
"""Traduce un Estilo (tokens de `_estilos`) a ttk.Style y a los widgets clásicos de Tk."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import font as tkfont
from tkinter import ttk

from ..estilos import Estilo, elegir_fuente


@dataclass
class Fuentes:
    base: tuple
    peque: tuple
    negrita: tuple
    titulo: tuple
    grande: tuple
    mono: tuple
    mono_peque: tuple


def mezclar(c1: str, c2: str, t: float) -> str:
    """Color intermedio entre c1 y c2 (t=0 → c1, t=1 → c2)."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b, strict=True))


def aplicar(root: tk.Tk, e: Estilo) -> Fuentes:
    familias = tkfont.families(root)
    fam = elegir_fuente(e["fuente"], familias)
    fam_mono = elegir_fuente(e["mono"], familias, "TkFixedFont")
    f = Fuentes(
        base=(fam, 10), peque=(fam, 9), negrita=(fam, 10, "bold"), titulo=(fam, 13, "bold"),
        grande=(fam, 22, "bold"), mono=(fam_mono, 10), mono_peque=(fam_mono, 10),
    )

    root.configure(bg=e["fondo"])
    # Colores por defecto de widgets clásicos (Text, Listbox, menús y la lista del Combobox).
    for patron, valor in (
        ("*Background", e["panel"]), ("*Foreground", e["texto"]),
        ("*selectBackground", e["acento"]), ("*selectForeground", e.sobre_acento),
        ("*TCombobox*Listbox.background", e["panel2"]), ("*TCombobox*Listbox.foreground", e["texto"]),
        ("*TCombobox*Listbox.selectBackground", e["acento"]),
        ("*TCombobox*Listbox.selectForeground", e.sobre_acento),
        ("*TCombobox*Listbox.font", f.base),
    ):
        root.option_add(patron, valor)

    s = ttk.Style(root)
    s.theme_use("clam")
    hover = mezclar(e["panel2"], e["acento"], 0.18)
    s.configure(".", background=e["fondo"], foreground=e["texto"], font=f.base,
                bordercolor=e["linea"], darkcolor=e["panel"], lightcolor=e["panel"],
                troughcolor=e["panel"], focuscolor=e["acento"], selectbackground=e["acento"],
                selectforeground=e.sobre_acento, insertcolor=e["texto"], fieldbackground=e["panel2"])
    s.configure("TFrame", background=e["fondo"])
    s.configure("Panel.TFrame", background=e["panel"])
    s.configure("Tarjeta.TFrame", background=e["panel"], bordercolor=e["linea2"], relief="solid",
                borderwidth=1)
    s.configure("TLabel", background=e["fondo"], foreground=e["texto"])
    for nombre, bg in (("Panel", e["panel"]), ("Tarjeta", e["panel"])):
        s.configure(f"{nombre}.TLabel", background=bg, foreground=e["texto"])
        s.configure(f"{nombre}Tenue.TLabel", background=bg, foreground=e["tenue"], font=f.peque)
        s.configure(f"{nombre}Acento.TLabel", background=bg, foreground=e["acento"], font=f.negrita)
        s.configure(f"{nombre}Grande.TLabel", background=bg, foreground=e["acento"], font=f.grande)
        s.configure(f"{nombre}Grande2.TLabel", background=bg, foreground=e["acento2"], font=f.grande)
        s.configure(f"{nombre}Mono.TLabel", background=bg, foreground=e["texto"], font=f.mono)
    s.configure("Tenue.TLabel", foreground=e["tenue"], font=f.peque)
    s.configure("Titulo.TLabel", foreground=e["acento"], font=f.titulo)
    s.configure("Ok.TLabel", foreground=e["ok"])
    s.configure("Peligro.TLabel", foreground=e["peligro"])
    s.configure("Aviso.TLabel", foreground=e["aviso"])

    s.configure("TButton", background=e["panel2"], foreground=e["texto"], bordercolor=e["linea2"],
                padding=(12, 6), relief="flat", font=f.base)
    s.map("TButton", background=[("disabled", e["panel"]), ("pressed", e["linea2"]), ("active", hover)],
          foreground=[("disabled", e["tenue"])], bordercolor=[("focus", e["acento"])])
    s.configure("Acento.TButton", background=e["acento"], foreground=e.sobre_acento,
                bordercolor=e["acento"], font=f.negrita)
    s.map("Acento.TButton", background=[("disabled", e["panel2"]), ("pressed", e["acento2"]),
                                        ("active", mezclar(e["acento"], e["texto"], 0.25))],
          foreground=[("disabled", e["tenue"])])
    s.configure("Peligro.TButton", background=e["panel2"], foreground=e["peligro"],
                bordercolor=e["peligro"])
    s.map("Peligro.TButton", background=[("active", mezclar(e["panel2"], e["peligro"], 0.2))])

    # Navegación lateral.
    s.configure("Nav.TButton", background=e["panel"], foreground=e["tenue"], anchor="w",
                padding=(18, 10), borderwidth=0, font=f.negrita)
    s.map("Nav.TButton", background=[("active", e["panel2"])], foreground=[("active", e["texto"])])
    s.configure("NavActivo.TButton", background=e["acento"], foreground=e.sobre_acento, anchor="w",
                padding=(18, 10), borderwidth=0, font=f.negrita)
    s.map("NavActivo.TButton", background=[("active", e["acento"])])

    s.configure("TEntry", fieldbackground=e["panel2"], foreground=e["texto"], bordercolor=e["linea2"],
                insertcolor=e["acento"], padding=5)
    s.map("TEntry", bordercolor=[("focus", e["acento"])], fieldbackground=[("disabled", e["panel"])],
          foreground=[("disabled", e["tenue"])])
    s.configure("TCombobox", fieldbackground=e["panel2"], foreground=e["texto"], background=e["panel2"],
                arrowcolor=e["acento"], bordercolor=e["linea2"], padding=4)
    s.map("TCombobox", fieldbackground=[("readonly", e["panel2"]), ("disabled", e["panel"])],
          foreground=[("readonly", e["texto"]), ("disabled", e["tenue"])],
          selectbackground=[("readonly", e["panel2"])], selectforeground=[("readonly", e["texto"])],
          bordercolor=[("focus", e["acento"])], background=[("active", hover)])
    for w in ("TCheckbutton", "TRadiobutton"):
        for nombre, bg in (("", e["fondo"]), ("Panel.", e["panel"])):
            s.configure(f"{nombre}{w}", background=bg, foreground=e["texto"],
                        indicatorbackground=e["panel2"], indicatorforeground=e["acento"],
                        upperbordercolor=e["linea2"], lowerbordercolor=e["linea2"])
            s.map(f"{nombre}{w}", background=[("active", bg)],
                  indicatorbackground=[("selected", e["acento"]), ("active", hover)],
                  foreground=[("disabled", e["tenue"])])

    s.configure("Treeview", background=e["panel"], fieldbackground=e["panel"], foreground=e["texto"],
                bordercolor=e["linea"], rowheight=28, font=f.mono_peque)
    s.map("Treeview", background=[("selected", e["acento"])], foreground=[("selected", e.sobre_acento)])
    s.configure("Treeview.Heading", background=e["panel2"], foreground=e["acento"], font=f.negrita,
                bordercolor=e["linea"], relief="flat", padding=(6, 5))
    s.map("Treeview.Heading", background=[("active", hover)], foreground=[("!disabled", e["acento"])])
    for orient in ("Vertical", "Horizontal"):
        s.configure(f"{orient}.TScrollbar", background=e["panel2"], troughcolor=e["panel"],
                    bordercolor=e["panel"], arrowcolor=e["tenue"], gripcount=0)
        s.map(f"{orient}.TScrollbar", background=[("active", e["linea2"])])
    s.configure("TSeparator", background=e["linea"])
    return f


def caja_texto(padre, e: Estilo, f: Fuentes, **kw) -> tk.Text:
    """Text de solo lectura con etiquetas de color ok / peligro / aviso / tenue / acento."""
    t = tk.Text(padre, bg=e["panel"], fg=e["texto"], insertbackground=e["acento"], relief="flat",
                highlightthickness=1, highlightbackground=e["linea"], highlightcolor=e["acento"],
                selectbackground=e["acento"], selectforeground=e.sobre_acento, font=f.mono_peque,
                padx=10, pady=8, wrap="word", **kw)
    for etiqueta, color in (("ok", e["ok"]), ("peligro", e["peligro"]), ("aviso", e["aviso"]),
                            ("tenue", e["tenue"]), ("acento", e["acento"])):
        t.tag_configure(etiqueta, foreground=color)
    t.tag_configure("titulo", foreground=e["acento"], font=f.negrita)
    t.configure(state="disabled")
    return t


def escribir(t: tk.Text, texto: str, etiqueta: str | None = None, limpiar: bool = False) -> None:
    t.configure(state="normal")
    if limpiar:
        t.delete("1.0", "end")
    t.insert("end", texto, etiqueta or ())
    t.see("end")
    t.configure(state="disabled")
