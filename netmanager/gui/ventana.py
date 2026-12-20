# SPDX-License-Identifier: LicenseRef-AllRightsReserved
# © 2026 3spC0d3x · GHOST//IDE
"""Ventana principal: cabecera, navegación lateral, secciones y barra de estado."""

from __future__ import annotations

import contextlib
import queue
import threading
import tkinter as tk
import traceback
from tkinter import ttk

from .. import APP_NOMBRE, __version__, windows
from ..config import Ajustes, carpeta_datos
from ..estilos import cargar_estilos, elegir
from ..perfiles import AlmacenPerfiles
from ..red import MedidorTrafico, formatear_velocidad, listar_adaptadores
from . import secciones, tema
from .widgets import avisar, preguntar

SECCIONES = (
    ("resumen", "RESUMEN", secciones.Resumen),
    ("adaptadores", "ADAPTADORES", secciones.Adaptadores),
    ("perfiles", "PERFILES", secciones.Perfiles),
    ("dns", "DNS", secciones.Dns),
    ("diagnostico", "DIAGNÓSTICO", secciones.Diagnostico),
    ("conexiones", "CONEXIONES", secciones.Conexiones),
)


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(f"{APP_NOMBRE} {__version__}")
        self.root.geometry("1260x760")
        self.root.minsize(960, 620)
        self.ajustes = Ajustes()
        self.estilos, self.estilo_defecto, self.carpeta_estilos = cargar_estilos()
        self.estilo = elegir(self.estilos, self.ajustes.get("estilo"), self.estilo_defecto)
        self.perfiles = AlmacenPerfiles(carpeta_datos() / "perfiles.json")
        self.perfiles.cargar()
        self.medidor = MedidorTrafico()
        self.adaptadores = listar_adaptadores()
        self.config_ip: dict = {}
        self.admin = windows.es_administrador()
        self._cola: queue.Queue = queue.Queue()
        self.seccion_actual = self.ajustes.get("seccion", "resumen")
        if self.seccion_actual not in {s[0] for s in SECCIONES}:
            self.seccion_actual = "resumen"
        self.secciones: dict = {}
        self.construir()
        self.medidor.medir()
        self._temporizadores = {
            "cola": self.root.after(100, self._procesar_cola),
            "tic": self.root.after(1000, self._tic),
        }
        self.root.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.refrescar_adaptadores()
        if self.perfiles.error_carga:
            self.root.after(300, lambda: avisar(self.root, self.estilo, self.f, "Perfiles",
                                                self.perfiles.error_carga, tono="aviso"))

    # ---------- construcción ----------
    def construir(self) -> None:
        for hijo in self.root.winfo_children():
            hijo.destroy()
        e = self.estilo
        self.f = tema.aplicar(self.root, e)

        cab = ttk.Frame(self.root, style="Panel.TFrame", padding=(18, 10))
        cab.pack(fill="x")
        ttk.Label(cab, text="▸ NETWORK//MANAGER", style="PanelAcento.TLabel",
                  font=self.f.titulo).pack(side="left")
        ttk.Label(cab, text=f"v{__version__}", style="PanelTenue.TLabel").pack(side="left", padx=10)

        combo = ttk.Combobox(cab, state="readonly", width=18,
                             values=[x.nombre for x in self.estilos.values()])
        combo.set(e.nombre)
        combo.bind("<<ComboboxSelected>>", lambda _ev: self.cambiar_estilo(combo.get()))
        combo.pack(side="right")
        ttk.Label(cab, text="ESTILO", style="PanelTenue.TLabel").pack(side="right", padx=(16, 6))
        if self.admin:
            ttk.Label(cab, text="● ADMINISTRADOR", style="Panel.TLabel", foreground=e["ok"],
                      font=self.f.negrita).pack(side="right", padx=8)
        elif windows.ES_WINDOWS:
            ttk.Button(cab, text="● SIN ADMIN · reabrir como admin", style="TButton",
                       command=self.pedir_admin).pack(side="right", padx=8)
        tk.Frame(self.root, bg=e["linea2"], height=1).pack(fill="x")

        estado = ttk.Frame(self.root, style="Panel.TFrame", padding=(14, 5))
        estado.pack(side="bottom", fill="x")
        self.lbl_estado = ttk.Label(estado, text="Listo.", style="PanelTenue.TLabel")
        self.lbl_estado.pack(side="left")
        self.lbl_vel = ttk.Label(estado, text="", style="PanelMono.TLabel")
        self.lbl_vel.pack(side="right")
        tk.Frame(self.root, bg=e["linea"], height=1).pack(side="bottom", fill="x")

        cuerpo = ttk.Frame(self.root)
        cuerpo.pack(fill="both", expand=True)
        nav = ttk.Frame(cuerpo, style="Panel.TFrame", width=200)
        nav.pack(side="left", fill="y")
        nav.pack_propagate(False)
        tk.Frame(cuerpo, bg=e["linea"], width=1).pack(side="left", fill="y")
        self.botones_nav = {}
        ttk.Frame(nav, style="Panel.TFrame", height=12).pack(fill="x")
        for clave, texto, _cls in SECCIONES:
            b = ttk.Button(nav, text=texto, style="Nav.TButton", command=lambda c=clave: self.mostrar(c))
            b.pack(fill="x")
            self.botones_nav[clave] = b
        ttk.Label(nav, text="3spC0d3x · GHOST//IDE", style="PanelTenue.TLabel").pack(side="bottom", pady=10)

        self.contenedor = ttk.Frame(cuerpo, padding=18)
        self.contenedor.pack(side="left", fill="both", expand=True)
        self.secciones = {}
        for clave, _texto, cls in SECCIONES:
            seccion = cls(self.contenedor, self)
            seccion.construir()
            self.secciones[clave] = seccion
        self.mostrar(self.seccion_actual)

    def mostrar(self, clave: str) -> None:
        for c, s in self.secciones.items():
            if c == clave:
                s.marco.pack(fill="both", expand=True)
                s.al_mostrar()
            else:
                s.marco.pack_forget()
        for c, b in self.botones_nav.items():
            b.configure(style="NavActivo.TButton" if c == clave else "Nav.TButton")
        self.seccion_actual = clave
        self.ajustes.set("seccion", clave)

    def cambiar_estilo(self, nombre: str) -> None:
        nuevo = next((x for x in self.estilos.values() if x.nombre == nombre), None)
        if not nuevo or nuevo.id == self.estilo.id:
            return
        self.estilo = nuevo
        self.ajustes.set("estilo", nuevo.id)
        self.construir()
        self.estado(f"Estilo: {nuevo.nombre}")

    # ---------- utilidades para las secciones ----------
    def estado(self, texto: str, tono: str | None = None) -> None:
        color = {"ok": "ok", "peligro": "peligro", "aviso": "aviso"}.get(tono or "", "tenue")
        self.lbl_estado.configure(text=texto, foreground=self.estilo[color])

    def en_segundo_plano(self, trabajo, al_terminar=None, al_fallar=None) -> None:
        """Ejecuta `trabajo()` en un hilo y llama a `al_terminar(resultado)` en el hilo de Tk."""

        def hilo():
            try:
                self._cola.put((al_terminar, trabajo(), None))
            except Exception as exc:  # se enseña al usuario
                traceback.print_exc()
                self._cola.put((al_fallar, None, exc))

        threading.Thread(target=hilo, daemon=True).start()

    def _procesar_cola(self) -> None:
        try:
            while True:
                try:
                    funcion, resultado, error = self._cola.get_nowait()
                except queue.Empty:
                    break
                try:
                    if error is not None:
                        if funcion:
                            funcion(error)
                        else:
                            self.estado(f"Error: {error}", "peligro")
                    elif funcion:
                        funcion(resultado)
                except tk.TclError:
                    # El resultado llegó después de cambiar de estilo y su widget ya no existe.
                    pass
                except Exception:  # un fallo en un resultado no debe parar los siguientes
                    traceback.print_exc()
        finally:
            self._temporizadores["cola"] = self.root.after(100, self._procesar_cola)

    def preguntar(self, *a, **kw) -> bool:
        return preguntar(self.root, self.estilo, self.f, *a, **kw)

    def avisar(self, *a, **kw) -> None:
        avisar(self.root, self.estilo, self.f, *a, **kw)

    def refrescar_adaptadores(self, al_terminar=None) -> None:
        self.estado("Leyendo adaptadores…")

        def trabajo():
            extra = windows.leer_configuracion_ip()
            return extra, listar_adaptadores(extra)

        def listo(res):
            self.config_ip, self.adaptadores = res
            for s in self.secciones.values():
                s.adaptadores_cambiados()
            self.estado(f"{sum(a.activo and not a.virtual for a in self.adaptadores)} adaptadores activos.")
            if al_terminar:
                al_terminar()

        self.en_segundo_plano(trabajo, listo)

    def nombres_adaptadores(self, solo_fisicos: bool = True) -> list[str]:
        return [a.nombre for a in self.adaptadores if not (solo_fisicos and a.virtual)]

    def adaptador(self, nombre: str):
        return next((a for a in self.adaptadores if a.nombre == nombre), None)

    def pedir_admin(self) -> None:
        if self.preguntar("Permisos de administrador",
                          "Para cambiar IP o DNS, Windows pide permisos de administrador. "
                          "La app se cerrará y se abrirá de nuevo con el aviso de Windows.",
                          si="Reabrir", tono="aviso") and windows.reiniciar_como_administrador():
            self.cerrar()

    def ejecutar_cambios(self, titulo: str, cmds: list[list[str]], al_terminar=None,
                         necesita_admin: bool = True) -> None:
        """Enseña los comandos exactos, pide confirmación y los ejecuta en segundo plano."""
        if not windows.ES_WINDOWS:
            self.avisar(titulo, "Aplicar cambios de red solo funciona en Windows.",
                        "\n".join(windows.texto_comando(c) for c in cmds), tono="aviso")
            return
        if necesita_admin and not self.admin:
            self.pedir_admin()
            return
        detalle = "\n".join(windows.texto_comando(c) for c in cmds)
        if not self.preguntar(titulo, "Se van a ejecutar estos comandos. Tu conexión puede cortarse "
                              "unos segundos.", detalle):
            return
        self.estado(f"{titulo}…")

        def listo(res):
            ok, salida = res
            self.estado(f"{titulo}: {'hecho' if ok else 'falló'}", "ok" if ok else "peligro")
            if not ok:
                self.avisar(titulo, "Windows devolvió un error.", salida, tono="peligro")
            self.refrescar_adaptadores()
            if al_terminar:
                al_terminar(ok, salida)

        self.en_segundo_plano(lambda: windows.ejecutar_varios(cmds), listo)

    # ---------- bucle de 1 s ----------
    def _tic(self) -> None:
        try:
            velocidades = self.medidor.medir()
            baj, sub = velocidades.get("", (0.0, 0.0))
            self.lbl_vel.configure(text=f"↓ {formatear_velocidad(baj)}   ↑ {formatear_velocidad(sub)}")
            for s in self.secciones.values():
                s.tic()
        except tk.TclError:
            return  # ventana cerrándose
        self._temporizadores["tic"] = self.root.after(1000, self._tic)

    def cerrar(self) -> None:
        """Cancela los temporizadores antes de destruir la ventana (sin avisos de Tcl al salir)."""
        for ident in self._temporizadores.values():
            with contextlib.suppress(tk.TclError):
                self.root.after_cancel(ident)
        self.root.destroy()

    def ejecutar(self) -> None:
        self.root.mainloop()


def main() -> None:
    App().ejecutar()
