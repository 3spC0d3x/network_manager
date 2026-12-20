# SPDX-License-Identifier: LicenseRef-AllRightsReserved
# © 2026 3spC0d3x · GHOST//IDE
"""Las seis secciones de la ventana. Cada una recibe la App para usar estado y utilidades."""

from __future__ import annotations

import ipaddress
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from .. import diagnostico, windows
from ..perfiles import DNS_PREDEFINIDOS, ErrorValidacion, Perfil
from ..red import formatear_bytes, formatear_velocidad, listar_conexiones
from .tema import caja_texto, escribir
from .widgets import GraficaTrafico


class Seccion:
    titulo = ""
    subtitulo = ""

    def __init__(self, padre, app):
        self.app, self.e, self.f = app, app.estilo, app.f
        self.marco = ttk.Frame(padre)
        cab = ttk.Frame(self.marco)
        cab.pack(fill="x", pady=(0, 14))
        ttk.Label(cab, text=self.titulo, style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(cab, text=self.subtitulo, style="Tenue.TLabel").pack(anchor="w", pady=(2, 0))

    # La ventana llama a construir() justo después de crear la sección.
    def construir(self) -> None:
        """Crea los widgets de la sección."""

    def al_mostrar(self) -> None:
        """Se llama cada vez que el usuario abre la sección."""

    def tic(self) -> None:
        """Se llama cada segundo con el tráfico ya medido."""

    def adaptadores_cambiados(self) -> None:
        """Se llama cuando se vuelve a leer la lista de adaptadores."""

    def tarjeta(self, padre, titulo: str) -> ttk.Frame:
        t = ttk.Frame(padre, style="Tarjeta.TFrame", padding=14)
        ttk.Label(t, text=titulo.upper(), style="TarjetaTenue.TLabel").pack(anchor="w")
        return t

    def tabla(self, padre, columnas, altura: int = 12) -> ttk.Treeview:
        marco = ttk.Frame(padre)
        marco.pack(fill="both", expand=True)
        tv = ttk.Treeview(marco, columns=[c[0] for c in columnas], show="headings", height=altura)
        for clave, texto, ancho in columnas:
            tv.heading(clave, text=texto, anchor="w", command=lambda c=clave: _ordenar(tv, c, False))
            tv.column(clave, width=ancho, minwidth=40, stretch=True, anchor="w")
        barra = ttk.Scrollbar(marco, orient="vertical", command=tv.yview)
        barra_h = ttk.Scrollbar(marco, orient="horizontal", command=tv.xview)

        def mover_h(inicio, fin):  # la barra horizontal solo aparece si algo no cabe
            if float(inicio) <= 0.0 and float(fin) >= 1.0:
                barra_h.grid_remove()
            else:
                barra_h.grid()
            barra_h.set(inicio, fin)

        tv.configure(yscrollcommand=barra.set, xscrollcommand=mover_h)
        marco.columnconfigure(0, weight=1)
        marco.rowconfigure(0, weight=1)
        tv.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        barra_h.grid(row=1, column=0, sticky="ew")
        tv.tag_configure("apagado", foreground=self.e["tenue"])
        tv.tag_configure("escucha", foreground=self.e["acento"])
        return tv

    def campo(self, padre, fila: int, texto: str, widget, ayuda: str = "") -> None:
        ttk.Label(padre, text=texto, style="Panel.TLabel").grid(row=fila, column=0, sticky="w", pady=4,
                                                                padx=(0, 12))
        widget.grid(row=fila, column=1, sticky="ew", pady=4)
        if ayuda:
            ttk.Label(padre, text=ayuda, style="PanelTenue.TLabel").grid(row=fila, column=2, sticky="w",
                                                                         padx=(10, 0))


def ajustar_columnas(tv: ttk.Treeview, fuente, fuente_titulo, maximo: int = 340) -> None:
    """Ancho de cada columna = su contenido más largo (con tope), para que nada se corte."""
    medir, medir_t = tkfont.Font(font=fuente).measure, tkfont.Font(font=fuente_titulo).measure
    filas = [tv.item(k, "values") for k in tv.get_children("")]
    for i, col in enumerate(tv["columns"]):
        ancho = medir_t(tv.heading(col, "text")) + 24
        for valores in filas:
            if i < len(valores):
                ancho = max(ancho, medir(str(valores[i])) + 20)
        # La última columna se estira para ocupar el hueco que sobre.
        tv.column(col, width=min(ancho, maximo), stretch=i == len(tv["columns"]) - 1)


def _ip_con_prefijo(ip: str, mascara: str) -> str:
    """('192.168.1.34', '255.255.255.0') -> '192.168.1.34/24'."""
    try:
        return f"{ip}/{ipaddress.IPv4Network(f'0.0.0.0/{mascara}').prefixlen}"
    except ValueError:
        return ip


def _resumir(lista: list[str]) -> str:
    """'1.1.1.1 +1' para que la tabla no se corte; el detalle enseña todos."""
    if not lista:
        return ""
    return lista[0] + (f" +{len(lista) - 1}" if len(lista) > 1 else "")


def _ordenar(tv: ttk.Treeview, col: str, invertir: bool) -> None:
    filas = [(tv.set(k, col), k) for k in tv.get_children("")]

    def clave(par):
        texto = par[0]
        try:
            return (0, float(texto.split()[0].replace(",", ".")), texto)
        except (ValueError, IndexError):
            return (1, 0.0, texto.lower())

    filas.sort(key=clave, reverse=invertir)
    for i, (_v, k) in enumerate(filas):
        tv.move(k, "", i)
    tv.heading(col, command=lambda: _ordenar(tv, col, not invertir))


# ------------------------------------------------------------------ RESUMEN
class Resumen(Seccion):
    titulo = "Resumen"
    subtitulo = "Tu conexión principal y el tráfico en tiempo real."

    def construir(self) -> None:
        fila = ttk.Frame(self.marco)
        fila.pack(fill="x")
        for i in range(4):
            fila.columnconfigure(i, weight=1, uniform="t")

        t = self.tarjeta(fila, "Conexión principal")
        t.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.lbl_nombre = ttk.Label(t, text="—", style="TarjetaAcento.TLabel")
        self.lbl_nombre.pack(anchor="w", pady=(6, 2))
        self.lbl_detalle = ttk.Label(t, text="", style="TarjetaMono.TLabel", justify="left")
        self.lbl_detalle.pack(anchor="w")

        t = self.tarjeta(fila, "Bajada")
        t.grid(row=0, column=1, sticky="nsew", padx=5)
        self.lbl_baj = ttk.Label(t, text="0", style="TarjetaGrande.TLabel")
        self.lbl_baj.pack(anchor="w", pady=(6, 0))
        self.lbl_baj_total = ttk.Label(t, text="", style="TarjetaTenue.TLabel")
        self.lbl_baj_total.pack(anchor="w")

        t = self.tarjeta(fila, "Subida")
        t.grid(row=0, column=2, sticky="nsew", padx=5)
        self.lbl_sub = ttk.Label(t, text="0", style="TarjetaGrande2.TLabel")
        self.lbl_sub.pack(anchor="w", pady=(6, 0))
        self.lbl_sub_total = ttk.Label(t, text="", style="TarjetaTenue.TLabel")
        self.lbl_sub_total.pack(anchor="w")

        t = self.tarjeta(fila, "Internet")
        t.grid(row=0, column=3, sticky="nsew", padx=(10, 0))
        self.lbl_internet = ttk.Label(t, text="sin comprobar", style="TarjetaAcento.TLabel")
        self.lbl_internet.pack(anchor="w", pady=(6, 2))
        self.lbl_internet2 = ttk.Label(t, text="", style="TarjetaTenue.TLabel", wraplength=220)
        self.lbl_internet2.pack(anchor="w")
        ttk.Button(t, text="Comprobar", command=self.comprobar).pack(anchor="w", pady=(8, 0))

        barra = ttk.Frame(self.marco)
        barra.pack(fill="x", pady=(18, 6))
        ttk.Label(barra, text="TRÁFICO · últimos 60 s", style="Tenue.TLabel").pack(side="left")
        ttk.Label(barra, text="■ bajada", foreground=self.e["acento"]).pack(side="left", padx=(16, 0))
        ttk.Label(barra, text="■ subida", foreground=self.e["acento2"]).pack(side="left", padx=10)
        self.combo = ttk.Combobox(barra, state="readonly", width=32)
        self.combo.pack(side="right")
        self.combo.bind("<<ComboboxSelected>>", lambda _e: self.tic())
        ttk.Label(barra, text="Adaptador", style="Tenue.TLabel").pack(side="right", padx=6)
        self.grafica = GraficaTrafico(self.marco, self.e, self.f)
        self.grafica.pack(fill="both", expand=True)
        self.adaptadores_cambiados()

    def adaptadores_cambiados(self) -> None:
        nombres = ["Todos"] + [a.nombre for a in self.app.adaptadores if a.activo and not a.virtual]
        actual = self.combo.get()
        self.combo.configure(values=nombres)
        self.combo.set(actual if actual in nombres else "Todos")
        principal = next((a for a in self.app.adaptadores if a.activo and a.puerta_enlace), None) or \
            next((a for a in self.app.adaptadores if a.activo and a.ipv4 and not a.virtual), None)
        if not principal:
            self.lbl_nombre.configure(text="Sin conexión")
            self.lbl_detalle.configure(text="")
            return
        lineas = [f"IP      {principal.ip_principal or '—'}",
                  f"Router  {principal.puerta_enlace or '—'}",
                  f"DNS     {principal.dns[0] if principal.dns else '—'}"]
        lineas += [f"        {d}" for d in principal.dns[1:2]]
        if principal.velocidad_mbps:
            lineas.append(f"Enlace  {principal.velocidad_mbps} Mbps")
        self.lbl_nombre.configure(text=principal.nombre)
        self.lbl_detalle.configure(text="\n".join(lineas))

    def tic(self) -> None:
        medidor = self.app.medidor
        nombre = "" if self.combo.get() in ("", "Todos") else self.combo.get()
        baj, sub = medidor.actual.get(nombre, (0.0, 0.0))
        self.lbl_baj.configure(text=formatear_velocidad(baj))
        self.lbl_sub.configure(text=formatear_velocidad(sub))
        if nombre:
            tot = medidor.totales.get(nombre, (0, 0))
        else:
            tot = tuple(sum(v[i] for v in medidor.totales.values()) for i in (0, 1))
        self.lbl_baj_total.configure(text=f"total: {formatear_bytes(tot[0])}")
        self.lbl_sub_total.configure(text=f"total: {formatear_bytes(tot[1])}")
        if self.marco.winfo_ismapped():
            self.grafica.poner(medidor.historial.get(nombre, []))

    def comprobar(self) -> None:
        self.lbl_internet.configure(text="comprobando…", foreground=self.e["aviso"])

        def listo(pasos):
            ok = all(p[1] for p in pasos)
            alguno = any(p[1] for p in pasos)
            if ok:
                texto, color = "CONECTADO", "ok"
            elif alguno:
                texto, color = "PARCIAL", "aviso"
            else:
                texto, color = "SIN INTERNET", "peligro"
            self.lbl_internet.configure(text=texto, foreground=self.e[color])
            self.lbl_internet2.configure(text="\n".join(("✓ " if o else "✗ ") + n for n, o, _m in pasos))

        self.app.en_segundo_plano(diagnostico.comprobar_internet, listo)


# ------------------------------------------------------------------ ADAPTADORES
class Adaptadores(Seccion):
    titulo = "Adaptadores"
    subtitulo = "Todas las tarjetas de red del equipo. Haz clic en una para ver el detalle."
    COLUMNAS = (("nombre", "Nombre", 200), ("estado", "Estado", 70), ("ip", "IPv4", 150),
                ("gw", "Router", 115), ("dns", "DNS", 110), ("mac", "MAC", 140),
                ("vel", "Mbps", 60), ("dhcp", "DHCP", 60))

    def construir(self) -> None:
        barra = ttk.Frame(self.marco)
        barra.pack(fill="x", pady=(0, 8))
        self.ver_virtuales = tk.BooleanVar(value=False)
        ttk.Checkbutton(barra, text="Mostrar virtuales (VPN, WSL, Hyper-V…)", variable=self.ver_virtuales,
                        command=self.adaptadores_cambiados).pack(side="left")
        ttk.Button(barra, text="Actualizar", command=self.app.refrescar_adaptadores).pack(side="right")
        ttk.Button(barra, text="Copiar detalle", command=self.copiar).pack(side="right", padx=8)
        self.tv = self.tabla(self.marco, self.COLUMNAS, altura=10)
        self.tv.bind("<<TreeviewSelect>>", lambda _e: self.detalle())
        self.caja = caja_texto(self.marco, self.e, self.f, height=9)
        self.caja.pack(fill="x", pady=(10, 0))
        self.adaptadores_cambiados()

    def adaptadores_cambiados(self) -> None:
        seleccion = self.tv.selection()
        self.tv.delete(*self.tv.get_children())
        for a in self.app.adaptadores:
            if a.virtual and not self.ver_virtuales.get():
                continue
            ip = _ip_con_prefijo(*a.ipv4[0]) if a.ipv4 else ""
            dhcp = "—" if a.dhcp is None else ("sí" if a.dhcp else "no")
            self.tv.insert("", "end", iid=a.nombre, tags=() if a.activo else ("apagado",), values=(
                a.nombre, "activo" if a.activo else "apagado", ip, a.puerta_enlace,
                _resumir(a.dns), a.mac, a.velocidad_mbps or "", dhcp))
        validos = [s for s in seleccion if self.tv.exists(s)]
        if validos:
            self.tv.selection_set(validos)
        elif self.tv.get_children():
            self.tv.selection_set(self.tv.get_children()[0])
        ajustar_columnas(self.tv, self.f.mono_peque, self.f.negrita)
        self.detalle()

    def texto_detalle(self) -> str:
        sel = self.tv.selection()
        a = self.app.adaptador(sel[0]) if sel else None
        if not a:
            return ""
        lineas = [a.nombre, f"  Estado        {'activo' if a.activo else 'apagado'}",
                  f"  MAC           {a.mac or '—'}", f"  MTU           {a.mtu or '—'}"]
        lineas += [f"  IPv4          {ip}  /  {m}" for ip, m in a.ipv4] or ["  IPv4          —"]
        lineas += [f"  IPv6          {ip}" for ip in a.ipv6]
        lineas += [f"  Router        {a.puerta_enlace or '—'}", f"  DNS           {', '.join(a.dns) or '—'}",
                   f"  DHCP          {'—' if a.dhcp is None else ('sí' if a.dhcp else 'no (IP fija)')}"]
        tot = self.app.medidor.totales.get(a.nombre)
        if tot:
            lineas.append(f"  Tráfico       ↓ {formatear_bytes(tot[0])}   ↑ {formatear_bytes(tot[1])}")
        return "\n".join(lineas)

    def detalle(self) -> None:
        escribir(self.caja, self.texto_detalle(), limpiar=True)

    def copiar(self) -> None:
        texto = self.texto_detalle()
        if texto:
            self.app.root.clipboard_clear()
            self.app.root.clipboard_append(texto)
            self.app.estado("Detalle copiado al portapapeles.", "ok")


# ------------------------------------------------------------------ PERFILES
class Perfiles(Seccion):
    titulo = "Perfiles de red"
    subtitulo = "Guarda configuraciones (IP fija o automática + DNS) y cámbialas con un clic."

    def construir(self) -> None:
        cuerpo = ttk.Frame(self.marco)
        cuerpo.pack(fill="both", expand=True)
        izq = ttk.Frame(cuerpo, width=250)
        izq.pack(side="left", fill="y")
        izq.pack_propagate(False)
        self.lista = tk.Listbox(izq, bg=self.e["panel"], fg=self.e["texto"], relief="flat",
                                highlightthickness=1, highlightbackground=self.e["linea"],
                                highlightcolor=self.e["acento"], selectbackground=self.e["acento"],
                                selectforeground=self.e.sobre_acento, font=self.f.base,
                                activestyle="none", exportselection=False)
        self.lista.pack(fill="both", expand=True)
        self.lista.bind("<<ListboxSelect>>", lambda _e: self.cargar_seleccion())
        fila = ttk.Frame(izq)
        fila.pack(fill="x", pady=(8, 0))
        ttk.Button(fila, text="+ Nuevo", command=self.nuevo).pack(side="left")
        ttk.Button(fila, text="Borrar", style="Peligro.TButton", command=self.borrar).pack(side="right")

        der = ttk.Frame(cuerpo, style="Tarjeta.TFrame", padding=18)
        der.pack(side="left", fill="both", expand=True, padx=(14, 0))
        der.columnconfigure(1, weight=1)
        self.v = {k: tk.StringVar() for k in ("nombre", "adaptador", "ip", "mascara", "gw", "dns1", "dns2")}
        self.modo = tk.StringVar(value="dhcp")
        self.dns_auto = tk.BooleanVar(value=True)
        self.nombre_original: str | None = None

        self.campo(der, 0, "Nombre", ttk.Entry(der, textvariable=self.v["nombre"]))
        self.combo_adap = ttk.Combobox(der, textvariable=self.v["adaptador"], state="readonly")
        self.campo(der, 1, "Adaptador", self.combo_adap)
        modos = ttk.Frame(der, style="Panel.TFrame")
        ttk.Radiobutton(modos, text="IP automática (DHCP)", value="dhcp", variable=self.modo,
                        style="Panel.TRadiobutton", command=self.actualizar_estado).pack(side="left")
        ttk.Radiobutton(modos, text="IP fija", value="fija", variable=self.modo,
                        style="Panel.TRadiobutton", command=self.actualizar_estado).pack(side="left", padx=16)
        self.campo(der, 2, "Dirección IP", modos)
        self.ent_ip = ttk.Entry(der, textvariable=self.v["ip"])
        self.campo(der, 3, "IP", self.ent_ip, "ej. 192.168.1.50")
        self.ent_mascara = ttk.Entry(der, textvariable=self.v["mascara"])
        self.campo(der, 4, "Máscara", self.ent_mascara, "255.255.255.0 o /24")
        self.ent_gw = ttk.Entry(der, textvariable=self.v["gw"])
        self.campo(der, 5, "Router", self.ent_gw, "puerta de enlace")
        ttk.Checkbutton(der, text="DNS automático", variable=self.dns_auto, style="Panel.TCheckbutton",
                        command=self.actualizar_estado).grid(row=6, column=1, sticky="w", pady=(10, 4))
        self.ent_dns1 = ttk.Entry(der, textvariable=self.v["dns1"])
        self.campo(der, 7, "DNS principal", self.ent_dns1)
        self.ent_dns2 = ttk.Entry(der, textvariable=self.v["dns2"])
        self.campo(der, 8, "DNS secundario", self.ent_dns2, "opcional")
        self.combo_pre = ttk.Combobox(der, state="readonly", values=list(DNS_PREDEFINIDOS))
        self.combo_pre.bind("<<ComboboxSelected>>", lambda _e: self.rellenar_dns())
        self.campo(der, 9, "Rellenar DNS con", self.combo_pre)

        self.lbl_error = ttk.Label(der, text="", style="Panel.TLabel", foreground=self.e["peligro"],
                                   wraplength=480)
        self.lbl_error.grid(row=10, column=0, columnspan=3, sticky="w", pady=(10, 0))
        botones = ttk.Frame(der, style="Panel.TFrame")
        botones.grid(row=11, column=0, columnspan=3, sticky="ew", pady=(14, 0))
        ttk.Button(botones, text="Copiar config. actual del adaptador",
                   command=self.desde_actual).pack(side="left")
        ttk.Button(botones, text="Aplicar al equipo…", style="Acento.TButton",
                   command=self.aplicar).pack(side="right")
        ttk.Button(botones, text="Guardar", command=self.guardar).pack(side="right", padx=8)
        self.refrescar_lista()
        self.adaptadores_cambiados()
        if self.app.perfiles.perfiles:
            self.lista.selection_set(0)
        else:
            self.nuevo()
        self.cargar_seleccion()

    def adaptadores_cambiados(self) -> None:
        self.combo_adap.configure(values=self.app.nombres_adaptadores())

    def refrescar_lista(self, seleccionar: str | None = None) -> None:
        self.lista.delete(0, "end")
        for i, p in enumerate(self.app.perfiles.perfiles):
            modo = "DHCP" if p.dhcp else p.ip
            self.lista.insert("end", f"  {p.nombre}   ·  {modo}")
            if seleccionar and p.nombre == seleccionar:
                self.lista.selection_set(i)

    def actualizar_estado(self) -> None:
        fija = self.modo.get() == "fija"
        for w in (self.ent_ip, self.ent_mascara, self.ent_gw):
            w.configure(state="normal" if fija else "disabled")
        manual = not self.dns_auto.get()
        for w in (self.ent_dns1, self.ent_dns2):
            w.configure(state="normal" if manual else "disabled")
        self.combo_pre.configure(state="readonly" if manual else "disabled")

    def poner(self, p: Perfil | None) -> None:
        p = p or Perfil(nombre="")
        self.nombre_original = p.nombre or None
        self.v["nombre"].set(p.nombre)
        nombres = self.app.nombres_adaptadores()
        self.v["adaptador"].set(p.adaptador or (nombres[0] if nombres else ""))
        self.modo.set("dhcp" if p.dhcp else "fija")
        self.v["ip"].set(p.ip)
        self.v["mascara"].set(p.mascara)
        self.v["gw"].set(p.puerta_enlace)
        self.dns_auto.set(p.dns_auto)
        self.v["dns1"].set(p.dns[0] if p.dns else "")
        self.v["dns2"].set(p.dns[1] if len(p.dns) > 1 else "")
        self.lbl_error.configure(text="")
        self.actualizar_estado()

    def leer(self) -> Perfil:
        return Perfil(nombre=self.v["nombre"].get(), adaptador=self.v["adaptador"].get(),
                      dhcp=self.modo.get() == "dhcp", ip=self.v["ip"].get(),
                      mascara=self.v["mascara"].get(), puerta_enlace=self.v["gw"].get(),
                      dns_auto=self.dns_auto.get(), dns=[self.v["dns1"].get(), self.v["dns2"].get()])

    def cargar_seleccion(self) -> None:
        sel = self.lista.curselection()
        if sel and sel[0] < len(self.app.perfiles.perfiles):
            self.poner(self.app.perfiles.perfiles[sel[0]])

    def nuevo(self) -> None:
        self.lista.selection_clear(0, "end")
        self.poner(None)

    def rellenar_dns(self) -> None:
        d1, d2 = DNS_PREDEFINIDOS[self.combo_pre.get()]
        self.v["dns1"].set(d1)
        self.v["dns2"].set(d2)

    def desde_actual(self) -> None:
        a = self.app.adaptador(self.v["adaptador"].get())
        if not a:
            self.lbl_error.configure(text="Elige un adaptador.")
            return
        ip, mascara = a.ipv4[0] if a.ipv4 else ("", "")
        self.modo.set("dhcp" if a.dhcp else "fija")
        self.v["ip"].set(ip)
        self.v["mascara"].set(mascara)
        self.v["gw"].set(a.puerta_enlace)
        self.dns_auto.set(bool(a.dhcp) or not a.dns)
        self.v["dns1"].set(a.dns[0] if a.dns else "")
        self.v["dns2"].set(a.dns[1] if len(a.dns) > 1 else "")
        if not self.v["nombre"].get().strip():
            self.v["nombre"].set(f"{a.nombre} (actual)")
        self.actualizar_estado()
        self.app.estado(f"Copiada la configuración actual de {a.nombre}.")

    def guardar(self) -> Perfil | None:
        try:
            p = self.app.perfiles.poner(self.leer(), self.nombre_original)
        except ErrorValidacion as e:
            self.lbl_error.configure(text=str(e))
            return None
        except OSError as e:
            self.lbl_error.configure(text=f"No se pudo guardar: {e}")
            return None
        self.lbl_error.configure(text="")
        self.nombre_original = p.nombre
        self.refrescar_lista(p.nombre)
        self.app.estado(f"Perfil «{p.nombre}» guardado.", "ok")
        return p

    def borrar(self) -> None:
        nombre = self.nombre_original
        if not nombre:
            return
        if self.app.preguntar("Borrar perfil", f"¿Borrar el perfil «{nombre}»? No cambia tu red.",
                              si="Borrar", tono="peligro"):
            self.app.perfiles.borrar(nombre)
            self.refrescar_lista()
            self.nuevo()
            self.app.estado(f"Perfil «{nombre}» borrado.")

    def aplicar(self) -> None:
        try:
            p = self.leer().validado()
            cmds = windows.comandos_perfil(p)
        except (ErrorValidacion, ValueError) as e:
            self.lbl_error.configure(text=str(e))
            return
        self.lbl_error.configure(text="")
        self.app.ejecutar_cambios(f"Aplicar «{p.nombre or 'perfil'}» a {p.adaptador}", cmds)


# ------------------------------------------------------------------ DNS
class Dns(Seccion):
    titulo = "DNS"
    subtitulo = "Compara servidores DNS públicos, cambia el de tu adaptador o vacía la caché."

    def construir(self) -> None:
        barra = ttk.Frame(self.marco)
        barra.pack(fill="x", pady=(0, 10))
        ttk.Label(barra, text="Adaptador").pack(side="left")
        self.combo = ttk.Combobox(barra, state="readonly", width=34)
        self.combo.pack(side="left", padx=8)
        self.combo.bind("<<ComboboxSelected>>", lambda _e: self.mostrar_actual())
        self.lbl_actual = ttk.Label(barra, text="", style="Tenue.TLabel")
        self.lbl_actual.pack(side="left", padx=8)

        self.tv = self.tabla(self.marco, [("nombre", "Servidor", 230), ("dns1", "Principal", 130),
                                          ("dns2", "Secundario", 140), ("ms", "Respuesta", 110)], altura=6)
        for nombre, (d1, d2) in DNS_PREDEFINIDOS.items():
            self.tv.insert("", "end", iid=nombre, values=(nombre, d1, d2, "—"))
        self.tv.tag_configure("mejor", foreground=self.e["ok"])

        fila = ttk.Frame(self.marco)
        fila.pack(fill="x", pady=10)
        ttk.Button(fila, text="Medir velocidad", command=self.medir).pack(side="left")
        ttk.Button(fila, text="Usar el seleccionado…", style="Acento.TButton",
                   command=self.usar_seleccionado).pack(side="left", padx=8)
        ttk.Button(fila, text="Volver a automático…", command=self.automatico).pack(side="left")
        ttk.Button(fila, text="Vaciar caché DNS", command=self.vaciar).pack(side="right")

        man = ttk.Frame(self.marco, style="Tarjeta.TFrame", padding=14)
        man.pack(fill="x", pady=(6, 0))
        ttk.Label(man, text="DNS PERSONALIZADO", style="TarjetaTenue.TLabel").grid(row=0, column=0,
                                                                                 columnspan=5, sticky="w")
        self.d1, self.d2 = tk.StringVar(), tk.StringVar()
        ttk.Label(man, text="Principal", style="Panel.TLabel").grid(row=1, column=0, pady=(8, 0))
        ttk.Entry(man, textvariable=self.d1, width=18).grid(row=1, column=1, padx=8, pady=(8, 0))
        ttk.Label(man, text="Secundario", style="Panel.TLabel").grid(row=1, column=2, pady=(8, 0))
        ttk.Entry(man, textvariable=self.d2, width=18).grid(row=1, column=3, padx=8, pady=(8, 0))
        ttk.Button(man, text="Aplicar…", command=self.personalizado).grid(row=1, column=4, pady=(8, 0))
        self.caja = caja_texto(self.marco, self.e, self.f, height=5)
        self.caja.pack(fill="both", expand=True, pady=(12, 0))
        escribir(self.caja, "«Medir velocidad» pregunta a cada servidor directamente (UDP 53) y no "
                            "cambia nada en tu equipo.\n", "tenue")
        self.adaptadores_cambiados()

    def adaptadores_cambiados(self) -> None:
        nombres = [a.nombre for a in self.app.adaptadores if not a.virtual]
        actual = self.combo.get()
        self.combo.configure(values=nombres)
        activo = next((a.nombre for a in self.app.adaptadores if a.activo and a.puerta_enlace), "")
        self.combo.set(actual if actual in nombres else activo or (nombres[0] if nombres else ""))
        self.mostrar_actual()

    def mostrar_actual(self) -> None:
        a = self.app.adaptador(self.combo.get())
        if not a:
            self.lbl_actual.configure(text="")
            return
        self.lbl_actual.configure(text=f"Ahora usa: {', '.join(a.dns) or 'automático / desconocido'}")

    def medir(self) -> None:
        servidores = list(DNS_PREDEFINIDOS.items())
        for nombre, _ in servidores:
            self.tv.set(nombre, "ms", "midiendo…")
            self.tv.item(nombre, tags=())

        def trabajo():
            return {n: diagnostico.medir_servidor_dns(d[0]) for n, d in servidores}

        def listo(res):
            validos = {n: ms for n, ms in res.items() if ms is not None}
            mejor = min(validos, key=validos.get) if validos else None
            for n, ms in res.items():
                self.tv.set(n, "ms", f"{ms:.0f} ms" if ms is not None else "sin respuesta")
                self.tv.item(n, tags=("mejor",) if n == mejor else ())
            if mejor:
                escribir(self.caja, f"Más rápido ahora mismo: {mejor} ({validos[mejor]:.0f} ms).\n", "ok")
            else:
                escribir(self.caja, "Ningún servidor respondió. ¿Hay conexión o un cortafuegos bloquea "
                                    "UDP 53?\n", "peligro")

        self.app.en_segundo_plano(trabajo, listo)

    def _aplicar(self, servidores: list[str] | None, titulo: str) -> None:
        try:
            cmds = windows.comandos_dns(self.combo.get(), servidores)
        except (ValueError, ErrorValidacion) as e:
            escribir(self.caja, f"{e}\n", "peligro")
            return

        def listo(ok, salida):
            escribir(self.caja, f"{titulo}: {'hecho' if ok else 'falló'}\n", "ok" if ok else "peligro")

        self.app.ejecutar_cambios(titulo, cmds, listo)

    def usar_seleccionado(self) -> None:
        sel = self.tv.selection()
        if not sel:
            escribir(self.caja, "Selecciona un servidor de la tabla.\n", "aviso")
            return
        self._aplicar(list(DNS_PREDEFINIDOS[sel[0]]), f"DNS {sel[0]} en {self.combo.get()}")

    def personalizado(self) -> None:
        servidores = [s for s in (self.d1.get().strip(), self.d2.get().strip()) if s]
        if not servidores:
            escribir(self.caja, "Escribe al menos el DNS principal.\n", "aviso")
            return
        self._aplicar(servidores, f"DNS personalizado en {self.combo.get()}")

    def automatico(self) -> None:
        self._aplicar(None, f"DNS automático en {self.combo.get()}")

    def vaciar(self) -> None:
        def listo(res):
            ok, salida = res
            escribir(self.caja, (salida or "Caché DNS vaciada.") + "\n", "ok" if ok else "peligro")

        self.app.en_segundo_plano(lambda: windows.ejecutar(windows.COMANDO_VACIAR_DNS), listo)


# ------------------------------------------------------------------ DIAGNÓSTICO
class Diagnostico(Seccion):
    titulo = "Diagnóstico"
    subtitulo = "Ping con latencia y jitter, resolución DNS y prueba de puertos TCP."

    def construir(self) -> None:
        barra = ttk.Frame(self.marco)
        barra.pack(fill="x")
        ttk.Label(barra, text="Destino").pack(side="left")
        self.host = tk.StringVar(value="1.1.1.1")
        entrada = ttk.Entry(barra, textvariable=self.host, width=30)
        entrada.pack(side="left", padx=8)
        entrada.bind("<Return>", lambda _e: self.ping())
        ttk.Label(barra, text="Puerto").pack(side="left", padx=(8, 0))
        self.puerto = tk.StringVar(value="443")
        ttk.Entry(barra, textvariable=self.puerto, width=7).pack(side="left", padx=8)
        ttk.Button(barra, text="Ping", style="Acento.TButton", command=self.ping).pack(side="left", padx=4)
        ttk.Button(barra, text="Resolver DNS", command=self.resolver).pack(side="left", padx=4)
        ttk.Button(barra, text="Probar puerto", command=self.puerto_tcp).pack(side="left", padx=4)
        ttk.Button(barra, text="Limpiar", command=lambda: escribir(self.caja, "", limpiar=True)).pack(
            side="right")
        rapidos = ttk.Frame(self.marco)
        rapidos.pack(fill="x", pady=(10, 10))
        ttk.Label(rapidos, text="Rápido:", style="Tenue.TLabel").pack(side="left")
        ttk.Button(rapidos, text="Router", command=self.ping_router).pack(side="left", padx=6)
        for etiqueta, host in (("Cloudflare", "1.1.1.1"), ("Google", "8.8.8.8"), ("google.com", "google.com")):
            ttk.Button(rapidos, text=etiqueta, command=lambda h=host: self.ping(h)).pack(side="left", padx=2)
        ttk.Button(rapidos, text="Comprobar Internet", command=self.internet).pack(side="left", padx=6)
        self.caja = caja_texto(self.marco, self.e, self.f)
        self.caja.pack(fill="both", expand=True)

    def _host(self, host: str | None = None) -> str | None:
        try:
            return diagnostico.validar_host(host or self.host.get())
        except ValueError as e:
            escribir(self.caja, f"{e}\n", "peligro")
            return None

    def _lanzar(self, titulo: str, trabajo, formatear) -> None:
        """Ejecuta la prueba en segundo plano y escribe título + resultado juntos al terminar,
        para que dos pruebas seguidas no se mezclen en el registro."""
        self.app.estado(f"{titulo}…")

        def bloque(lineas):
            escribir(self.caja, f"\n▸ {titulo}\n", "titulo")
            for texto, etiqueta in lineas:
                escribir(self.caja, f"  {texto}\n", etiqueta)
            self.app.estado(f"{titulo}: listo.")

        self.app.en_segundo_plano(trabajo, lambda r: bloque(formatear(r)),
                                  lambda e: bloque([(f"error: {e}", "peligro")]))

    def ping(self, host: str | None = None) -> None:
        host = self._host(host)
        if not host:
            return

        def formatear(res):
            r, _salida = res
            color = "ok" if r.recibidos == r.enviados else "aviso" if r.recibidos else "peligro"
            lineas = [(f"respuesta {i}: {t:.1f} ms", "tenue") for i, t in enumerate(r.tiempos_ms, 1)]
            return [*lineas, (r.resumen(), color)]

        self._lanzar(f"ping {host}", lambda: diagnostico.ping(host), formatear)

    def ping_router(self) -> None:
        router = next((a.puerta_enlace for a in self.app.adaptadores if a.activo and a.puerta_enlace), "")
        if router:
            self.ping(router)
        else:
            escribir(self.caja, "No se conoce la puerta de enlace (solo se lee en Windows).\n", "aviso")

    def resolver(self) -> None:
        host = self._host()
        if not host:
            return
        self._lanzar(f"resolver {host}", lambda: diagnostico.resolver(host),
                     lambda r: [(f"{', '.join(r[0])}  ({r[1]:.0f} ms)", "ok")])

    def puerto_tcp(self) -> None:
        host = self._host()
        if not host:
            return
        try:
            puerto = int(self.puerto.get())
        except ValueError:
            escribir(self.caja, "El puerto debe ser un número.\n", "peligro")
            return
        self._lanzar(f"tcp {host}:{puerto}", lambda: diagnostico.probar_puerto(host, puerto),
                     lambda r: [(r[2], "ok" if r[0] else "peligro")])

    def internet(self) -> None:
        self._lanzar("comprobar Internet", diagnostico.comprobar_internet,
                     lambda pasos: [(f"{'✓' if ok else '✗'} {n}: {m}", "ok" if ok else "peligro")
                                    for n, ok, m in pasos])


# ------------------------------------------------------------------ CONEXIONES
class Conexiones(Seccion):
    titulo = "Conexiones"
    subtitulo = "Qué programas tienen puertos abiertos o conexiones activas."

    def construir(self) -> None:
        barra = ttk.Frame(self.marco)
        barra.pack(fill="x", pady=(0, 8))
        self.solo_escucha = tk.BooleanVar(value=True)
        ttk.Checkbutton(barra, text="Solo puertos en escucha", variable=self.solo_escucha,
                        command=self.actualizar).pack(side="left")
        ttk.Label(barra, text="Filtrar").pack(side="left", padx=(20, 6))
        self.filtro = tk.StringVar()
        self.filtro.trace_add("write", lambda *_: self.pintar())
        ttk.Entry(barra, textvariable=self.filtro, width=24).pack(side="left")
        ttk.Button(barra, text="Actualizar", command=self.actualizar).pack(side="right")
        self.lbl = ttk.Label(barra, text="", style="Tenue.TLabel")
        self.lbl.pack(side="right", padx=10)
        self.tv = self.tabla(self.marco, [("proto", "Proto", 60), ("local", "Local", 190),
                                          ("remoto", "Remoto", 190), ("estado", "Estado", 110),
                                          ("pid", "PID", 70), ("proceso", "Proceso", 200)])
        self.datos = []
        self.cargado = False

    def al_mostrar(self) -> None:
        if not self.cargado:
            self.actualizar()

    def actualizar(self) -> None:
        self.cargado = True
        self.lbl.configure(text="leyendo…")
        solo = self.solo_escucha.get()

        def listo(datos):
            self.datos = datos
            self.pintar()

        self.app.en_segundo_plano(lambda: listar_conexiones(solo), listo)

    def pintar(self) -> None:
        filtro = self.filtro.get().strip().lower()
        self.tv.delete(*self.tv.get_children())
        n = 0
        for c in self.datos:
            valores = (c.protocolo, c.local, c.remoto, c.estado, c.pid or "", c.proceso)
            if filtro and filtro not in " ".join(str(v) for v in valores).lower():
                continue
            self.tv.insert("", "end", values=valores, tags=("escucha",) if c.estado == "LISTEN" else ())
            n += 1
        ajustar_columnas(self.tv, self.f.mono_peque, self.f.negrita, maximo=420)
        aviso = "" if self.datos or not windows.ES_WINDOWS else " (abre como admin para ver más)"
        self.lbl.configure(text=f"{n} conexiones{aviso}")
