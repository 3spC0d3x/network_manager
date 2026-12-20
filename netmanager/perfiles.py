# SPDX-License-Identifier: LicenseRef-AllRightsReserved
# © 2026 3spC0d3x · GHOST//IDE
"""Perfiles de red guardados (IP estática o DHCP + DNS) con validación estricta."""

from __future__ import annotations

import contextlib
import ipaddress
import json
import os
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path

# DNS públicos conocidos para elegir con un clic.
DNS_PREDEFINIDOS: dict[str, tuple[str, str]] = {
    "Cloudflare": ("1.1.1.1", "1.0.0.1"),
    "Cloudflare (bloquea malware)": ("1.1.1.2", "1.0.0.2"),
    "Google": ("8.8.8.8", "8.8.4.4"),
    "Quad9 (bloquea malware)": ("9.9.9.9", "149.112.112.112"),
    "AdGuard (bloquea anuncios)": ("94.140.14.14", "94.140.15.15"),
}


class ErrorValidacion(ValueError):
    """Dato de red no válido; el mensaje se enseña tal cual al usuario."""


def validar_ipv4(texto: str, campo: str = "IP") -> str:
    texto = (texto or "").strip()
    try:
        ip = ipaddress.IPv4Address(texto)
    except ValueError:
        raise ErrorValidacion(f"{campo}: «{texto}» no es una dirección IPv4 válida.") from None
    return str(ip)


def validar_mascara(texto: str) -> str:
    """Acepta 255.255.255.0 o /24 y devuelve siempre la forma con puntos."""
    texto = (texto or "").strip()
    try:
        if texto.startswith("/") or texto.isdigit():
            prefijo = int(texto.lstrip("/"))
            if not 0 < prefijo <= 32:
                raise ValueError
            return str(ipaddress.IPv4Network(f"0.0.0.0/{prefijo}").netmask)
        return str(ipaddress.IPv4Network(f"0.0.0.0/{texto}").netmask)
    except ValueError:
        raise ErrorValidacion(f"Máscara: «{texto}» no es válida (ej.: 255.255.255.0 o /24).") from None


@dataclass
class Perfil:
    nombre: str
    adaptador: str = ""
    dhcp: bool = True
    ip: str = ""
    mascara: str = ""
    puerta_enlace: str = ""
    dns_auto: bool = True
    dns: list[str] = field(default_factory=list)

    def validado(self) -> Perfil:
        """Devuelve una copia normalizada o lanza ErrorValidacion con un mensaje claro."""
        nombre = (self.nombre or "").strip()
        if not nombre:
            raise ErrorValidacion("El perfil necesita un nombre.")
        if len(nombre) > 60:
            raise ErrorValidacion("El nombre del perfil es demasiado largo (máx. 60).")
        p = Perfil(nombre=nombre, adaptador=(self.adaptador or "").strip(), dhcp=bool(self.dhcp),
                   dns_auto=bool(self.dns_auto))
        if not p.dhcp:
            p.ip = validar_ipv4(self.ip, "IP")
            p.mascara = validar_mascara(self.mascara)
            red = ipaddress.IPv4Network(f"{p.ip}/{p.mascara}", strict=False)
            ip = ipaddress.IPv4Address(p.ip)
            if red.prefixlen < 31 and ip in (red.network_address, red.broadcast_address):
                raise ErrorValidacion(f"IP: {p.ip} es la dirección de red o de difusión de {red}.")
            if (self.puerta_enlace or "").strip():
                p.puerta_enlace = validar_ipv4(self.puerta_enlace, "Puerta de enlace")
                if ipaddress.IPv4Address(p.puerta_enlace) not in red:
                    raise ErrorValidacion(f"Puerta de enlace: {p.puerta_enlace} no está en la red {red}.")
                if p.puerta_enlace == p.ip:
                    raise ErrorValidacion("La puerta de enlace no puede ser la misma IP del equipo.")
        if not p.dns_auto:
            dns = [d.strip() for d in self.dns if d and d.strip()]
            if not dns:
                raise ErrorValidacion("Pon al menos un DNS o marca «DNS automático».")
            if len(dns) > 2:
                raise ErrorValidacion("Máximo dos DNS (principal y secundario).")
            p.dns = [validar_ipv4(d, "DNS") for d in dns]
        return p


class AlmacenPerfiles:
    """Guarda los perfiles en un JSON. Escritura atómica para no corromperlo si se corta."""

    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)
        self.perfiles: list[Perfil] = []
        self.error_carga = ""

    def cargar(self) -> list[Perfil]:
        self.perfiles, self.error_carga = [], ""
        if not self.ruta.exists():
            return self.perfiles
        try:
            datos = json.loads(self.ruta.read_text(encoding="utf-8"))
            for d in datos.get("perfiles", []):
                campos = {k: d[k] for k in Perfil.__dataclass_fields__ if k in d}
                self.perfiles.append(Perfil(**campos).validado())
        except (OSError, ValueError, TypeError, AttributeError) as e:
            # Antes de que un guardado lo sobrescriba, se deja una copia del archivo dañado.
            self.perfiles = []
            copia = self.ruta.with_name(self.ruta.name + ".danado")
            with contextlib.suppress(OSError):
                copia.write_bytes(self.ruta.read_bytes())
            self.error_carga = f"No se pudo leer {self.ruta.name} ({e}). Copia guardada en {copia.name}."
        return self.perfiles

    def guardar(self) -> None:
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        datos = {"version": 1, "perfiles": [asdict(p) for p in self.perfiles]}
        fd, tmp = tempfile.mkstemp(dir=self.ruta.parent, prefix=".perfiles-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(datos, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.ruta)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    def poner(self, perfil: Perfil, nombre_anterior: str | None = None) -> Perfil:
        """Añade o reemplaza (por nombre) un perfil ya validado y guarda."""
        p = perfil.validado()
        clave = (nombre_anterior or p.nombre).lower()
        if nombre_anterior and nombre_anterior.lower() != p.nombre.lower() and self.buscar(p.nombre):
            raise ErrorValidacion(f"Ya existe un perfil llamado «{p.nombre}».")
        for i, actual in enumerate(self.perfiles):
            if actual.nombre.lower() == clave:
                self.perfiles[i] = p
                break
        else:
            self.perfiles.append(p)
        self.guardar()
        return p

    def borrar(self, nombre: str) -> bool:
        antes = len(self.perfiles)
        self.perfiles = [p for p in self.perfiles if p.nombre.lower() != nombre.lower()]
        if len(self.perfiles) != antes:
            self.guardar()
            return True
        return False

    def buscar(self, nombre: str) -> Perfil | None:
        return next((p for p in self.perfiles if p.nombre.lower() == nombre.lower()), None)
