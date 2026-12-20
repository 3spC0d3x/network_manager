# SPDX-License-Identifier: LicenseRef-AllRightsReserved
# © 2026 3spC0d3x · GHOST//IDE
"""Lectura de adaptadores y tráfico de red (solo lectura, sin permisos de administrador)."""

from __future__ import annotations

import socket
import time
from collections import deque
from dataclasses import dataclass, field

import psutil

# Adaptadores que casi nunca interesan en la lista principal.
_PALABRAS_VIRTUALES = (
    "loopback", "pseudo-interface", "vethernet", "virtualbox", "vmware", "hyper-v",
    "docker", "wsl", "isatap", "teredo", "bluetooth", "npcap",
)


@dataclass
class Adaptador:
    nombre: str
    activo: bool = False
    velocidad_mbps: int = 0
    mtu: int = 0
    mac: str = ""
    ipv4: list[tuple[str, str]] = field(default_factory=list)  # (ip, máscara)
    ipv6: list[str] = field(default_factory=list)
    puerta_enlace: str = ""
    dns: list[str] = field(default_factory=list)
    dhcp: bool | None = None

    @property
    def virtual(self) -> bool:
        nombre = self.nombre.lower()
        return nombre == "lo" or any(p in nombre for p in _PALABRAS_VIRTUALES)

    @property
    def ip_principal(self) -> str:
        return self.ipv4[0][0] if self.ipv4 else ""

    def a_dict(self) -> dict:
        return {
            "nombre": self.nombre, "activo": self.activo, "velocidad_mbps": self.velocidad_mbps,
            "mtu": self.mtu, "mac": self.mac, "ipv4": [{"ip": i, "mascara": m} for i, m in self.ipv4],
            "ipv6": self.ipv6, "puerta_enlace": self.puerta_enlace, "dns": self.dns,
            "dhcp": self.dhcp, "virtual": self.virtual,
        }


def listar_adaptadores(extra: dict | None = None) -> list[Adaptador]:
    """Devuelve los adaptadores del sistema, activos y físicos primero.

    `extra` es el resultado de `windows.leer_configuracion_ip()` (puerta de enlace, DNS, DHCP);
    si no se pasa, esos campos quedan vacíos.
    """
    extra = extra or {}
    direcciones = psutil.net_if_addrs()
    estados = psutil.net_if_stats()
    adaptadores = []
    for nombre, addrs in direcciones.items():
        a = Adaptador(nombre=nombre)
        st = estados.get(nombre)
        if st:
            a.activo, a.velocidad_mbps, a.mtu = bool(st.isup), int(st.speed or 0), int(st.mtu or 0)
        for d in addrs:
            if d.family == socket.AF_INET:
                a.ipv4.append((d.address, d.netmask or ""))
            elif d.family == socket.AF_INET6:
                a.ipv6.append(d.address.split("%")[0])
            elif d.family == psutil.AF_LINK and d.address:
                a.mac = d.address.replace("-", ":").upper()
        a.puerta_enlace = extra.get("gw", {}).get(nombre, "") or ""
        a.dns = list(extra.get("dns", {}).get(nombre, []) or [])
        dhcp = extra.get("dhcp", {}).get(nombre)
        a.dhcp = None if dhcp is None else str(dhcp).lower() in ("enabled", "true", "1")
        adaptadores.append(a)
    adaptadores.sort(key=lambda x: (x.virtual, not x.activo, not x.ipv4, x.nombre.lower()))
    return adaptadores


def formatear_bytes(n: float) -> str:
    """1536 -> '1.5 KB'. Usa base 1024, como el Explorador de Windows."""
    n = float(n)
    for unidad in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024 or unidad == "TB":
            return f"{n:.0f} {unidad}" if unidad == "B" else f"{n:.1f} {unidad}"
        n /= 1024
    return f"{n:.1f} TB"  # pragma: no cover


def formatear_velocidad(bytes_por_segundo: float) -> str:
    """Velocidad en bits por segundo, como la anuncian los operadores (Mbps)."""
    bits = float(bytes_por_segundo) * 8
    for unidad in ("bps", "Kbps", "Mbps", "Gbps"):
        if bits < 1000 or unidad == "Gbps":
            return f"{bits:.0f} {unidad}" if unidad == "bps" else f"{bits:.1f} {unidad}"
        bits /= 1000
    return f"{bits:.1f} Gbps"  # pragma: no cover


class MedidorTrafico:
    """Calcula la velocidad de subida/bajada a partir de los contadores del sistema.

    Guarda las últimas `muestras` velocidades por adaptador (y el total en la clave "")
    para dibujar la gráfica.
    """

    def __init__(self, muestras: int = 60, leer=None, reloj=time.monotonic):
        self._leer = leer or (lambda: psutil.net_io_counters(pernic=True))
        self._reloj = reloj
        self._previo: dict | None = None
        self._t_previo = 0.0
        self.muestras = muestras
        self.historial: dict[str, deque] = {}
        self.actual: dict[str, tuple[float, float]] = {}
        self.totales: dict[str, tuple[int, int]] = {}

    def _hist(self, nombre: str) -> deque:
        if nombre not in self.historial:
            self.historial[nombre] = deque([(0.0, 0.0)] * self.muestras, maxlen=self.muestras)
        return self.historial[nombre]

    def medir(self) -> dict[str, tuple[float, float]]:
        """Lee los contadores y devuelve {adaptador: (bajada B/s, subida B/s)}."""
        ahora = self._reloj()
        contadores = self._leer()
        self.totales = {n: (c.bytes_recv, c.bytes_sent) for n, c in contadores.items()}
        velocidades: dict[str, tuple[float, float]] = {}
        if self._previo is not None:
            dt = max(ahora - self._t_previo, 1e-6)
            tot_baj = tot_sub = 0.0
            for nombre, (recv, sent) in self.totales.items():
                antes = self._previo.get(nombre)
                if not antes:
                    continue
                # Un contador que baja (reinicio del adaptador) cuenta como 0, no como negativo.
                baj = max(recv - antes[0], 0) / dt
                sub = max(sent - antes[1], 0) / dt
                velocidades[nombre] = (baj, sub)
                self._hist(nombre).append((baj, sub))
                tot_baj += baj
                tot_sub += sub
            velocidades[""] = (tot_baj, tot_sub)
            self._hist("").append((tot_baj, tot_sub))
        self._previo, self._t_previo = self.totales, ahora
        self.actual = velocidades
        return velocidades


@dataclass
class Conexion:
    protocolo: str
    local: str
    remoto: str
    estado: str
    pid: int | None
    proceso: str


def listar_conexiones(solo_escucha: bool = False) -> list[Conexion]:
    """Conexiones TCP/UDP del equipo con el proceso dueño (si el sistema lo permite)."""
    try:
        conns = psutil.net_connections(kind="inet")
    except (psutil.AccessDenied, PermissionError):
        return []
    nombres: dict[int, str] = {}
    resultado = []
    for c in conns:
        tcp = c.type == socket.SOCK_STREAM
        estado = c.status if tcp else "UDP"
        if solo_escucha and not (estado == psutil.CONN_LISTEN or (not tcp and not c.raddr)):
            continue
        pid = c.pid
        if pid and pid not in nombres:
            try:
                nombres[pid] = psutil.Process(pid).name()
            except (psutil.Error, OSError):
                nombres[pid] = "?"
        resultado.append(Conexion(
            protocolo="TCP" if tcp else "UDP",
            local=_dir(c.laddr), remoto=_dir(c.raddr), estado=estado or "",
            pid=pid, proceso=nombres.get(pid, "") if pid else "",
        ))
    resultado.sort(key=lambda x: (x.estado != "LISTEN", x.protocolo, _puerto(x.local)))
    return resultado


def _dir(a) -> str:
    if not a:
        return ""
    ip, puerto = a[0], a[1]
    return f"[{ip}]:{puerto}" if ":" in ip else f"{ip}:{puerto}"


def _puerto(direccion: str) -> int:
    try:
        return int(direccion.rsplit(":", 1)[1])
    except (IndexError, ValueError):
        return 0
