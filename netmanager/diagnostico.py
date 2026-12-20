# SPDX-License-Identifier: LicenseRef-AllRightsReserved
# © 2026 3spC0d3x · GHOST//IDE
"""Pruebas de conectividad: ping, resolución DNS y puerto TCP."""

from __future__ import annotations

import ipaddress
import os
import re
import socket
import sys
import time
from dataclasses import dataclass
from itertools import pairwise

from .windows import ejecutar

_ETIQUETA = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
_HOST = re.compile(rf"^(?=.{{1,253}}$){_ETIQUETA}(?:\.{_ETIQUETA})*\.?$")
# "time=12ms", "tiempo=12ms", "tiempo<1m", "time=0.045 ms", "Zeit=3ms", "temps=4 ms"
_TIEMPO = re.compile(r"(?:time|tiempo|zeit|temps|tempo)\s*([=<])\s*(\d+(?:[.,]\d+)?)\s*m", re.IGNORECASE)


def validar_host(texto: str) -> str:
    """Nombre de equipo o IP. Rechaza cualquier cosa que pueda colarse como opción (-x)."""
    texto = (texto or "").strip()
    try:
        return str(ipaddress.ip_address(texto))
    except ValueError:
        pass
    if not _HOST.match(texto):
        raise ValueError(f"«{texto}» no es un nombre de equipo ni una IP válida.")
    return texto


def comando_ping(host: str, veces: int = 4, espera_ms: int = 1000) -> list[str]:
    host = validar_host(host)
    veces = max(1, min(int(veces), 20))
    if sys.platform == "win32":
        return ["ping", "-n", str(veces), "-w", str(int(espera_ms)), host]
    return ["ping", "-c", str(veces), "-W", str(max(1, espera_ms // 1000)), host]


@dataclass
class ResultadoPing:
    enviados: int
    recibidos: int
    tiempos_ms: list[float]

    @property
    def perdida(self) -> float:
        return 0.0 if not self.enviados else 100.0 * (self.enviados - self.recibidos) / self.enviados

    @property
    def media_ms(self) -> float | None:
        return sum(self.tiempos_ms) / len(self.tiempos_ms) if self.tiempos_ms else None

    @property
    def jitter_ms(self) -> float | None:
        t = self.tiempos_ms
        if len(t) < 2:
            return None
        return sum(abs(a - b) for a, b in pairwise(t)) / (len(t) - 1)

    def resumen(self) -> str:
        if not self.recibidos:
            return f"Sin respuesta ({self.enviados} enviados, 100% perdidos)."
        texto = f"{self.recibidos}/{self.enviados} respuestas · media {self.media_ms:.1f} ms"
        if self.jitter_ms is not None:
            texto += f" · jitter {self.jitter_ms:.1f} ms"
        return texto + f" · pérdida {self.perdida:.0f}%"


def interpretar_ping(salida: str, enviados: int) -> ResultadoPing:
    """Lee la salida de ping en inglés, español y otros idiomas comunes."""
    tiempos = []
    for linea in salida.splitlines():
        if "ttl" not in linea.lower():
            continue
        m = _TIEMPO.search(linea)
        if m:
            valor = float(m.group(2).replace(",", "."))
            tiempos.append(valor if m.group(1) == "=" else valor / 2)  # "<1ms" ≈ 0.5 ms
    return ResultadoPing(enviados=enviados, recibidos=len(tiempos), tiempos_ms=tiempos)


def ping(host: str, veces: int = 4) -> tuple[ResultadoPing, str]:
    cmd = comando_ping(host, veces)
    _, salida = ejecutar(cmd, tiempo=veces * 3 + 5)
    return interpretar_ping(salida, int(cmd[2])), salida


def resolver(host: str) -> tuple[list[str], float]:
    """Resuelve un nombre con el DNS del sistema. Devuelve (IPs, milisegundos)."""
    host = validar_host(host)
    t0 = time.perf_counter()
    infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    ms = (time.perf_counter() - t0) * 1000
    ips = list(dict.fromkeys(i[4][0] for i in infos))
    return ips, ms


def probar_puerto(host: str, puerto: int, espera: float = 3.0) -> tuple[bool, float, str]:
    """Abre una conexión TCP. Devuelve (abierto, milisegundos, mensaje)."""
    host = validar_host(host)
    puerto = int(puerto)
    if not 0 < puerto < 65536:
        raise ValueError("El puerto va de 1 a 65535.")
    t0 = time.perf_counter()
    try:
        with socket.create_connection((host, puerto), timeout=espera):
            ms = (time.perf_counter() - t0) * 1000
            return True, ms, f"{host}:{puerto} abierto ({ms:.0f} ms)"
    except TimeoutError:
        return False, espera * 1000, f"{host}:{puerto} sin respuesta en {espera:.0f} s"
    except OSError as e:
        ms = (time.perf_counter() - t0) * 1000
        return False, ms, f"{host}:{puerto} cerrado o inaccesible ({e.strerror or e})"


def _paquete_dns(nombre: str, ident: bytes) -> bytes:
    pregunta = b"".join(bytes([len(p)]) + p.encode("ascii") for p in nombre.rstrip(".").split("."))
    return ident + b"\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00" + pregunta + b"\x00\x00\x01\x00\x01"


def medir_servidor_dns(servidor: str, nombre: str = "example.com", intentos: int = 3,
                       espera: float = 2.0, puerto: int = 53) -> float | None:
    """Tiempo (ms) que tarda un servidor DNS concreto en responder una consulta A.

    Devuelve el mejor de `intentos`, o None si no responde. Consulta directa por UDP/53,
    así se compara el servidor aunque el equipo use otro DNS.
    """
    servidor = str(ipaddress.IPv4Address(servidor))
    nombre = validar_host(nombre)
    mejor = None
    for _ in range(max(1, intentos)):
        ident = os.urandom(2)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(espera)
            t0 = time.perf_counter()
            try:
                s.sendto(_paquete_dns(nombre, ident), (servidor, puerto))
                while True:
                    datos, origen = s.recvfrom(1500)
                    if origen[0] == servidor and datos[:2] == ident and len(datos) >= 12:
                        break
            except OSError:
                continue
            ms = (time.perf_counter() - t0) * 1000
            if (datos[3] & 0x0F) == 0:  # RCODE 0 = sin error
                mejor = ms if mejor is None else min(mejor, ms)
    return mejor


def comprobar_internet() -> list[tuple[str, bool, str]]:
    """Batería rápida: DNS del sistema, TCP a Cloudflare y a Google. No envía datos."""
    pasos = []
    try:
        ips, ms = resolver("one.one.one.one")
        pasos.append(("DNS del sistema", True, f"one.one.one.one → {ips[0]} ({ms:.0f} ms)"))
    except (OSError, ValueError) as e:
        pasos.append(("DNS del sistema", False, f"no resuelve nombres: {e}"))
    for nombre, ip in (("Cloudflare 1.1.1.1:443", "1.1.1.1"), ("Google 8.8.8.8:443", "8.8.8.8")):
        ok, _, msg = probar_puerto(ip, 443, 3)
        pasos.append((nombre, ok, msg))
    return pasos

