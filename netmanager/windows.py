# SPDX-License-Identifier: LicenseRef-AllRightsReserved
# © 2026 3spC0d3x · GHOST//IDE
"""Cambios reales de red en Windows (netsh / ipconfig) y lectura de puerta de enlace y DNS.

Todo se ejecuta con listas de argumentos (nunca con shell=True) y solo con datos ya
validados por `perfiles.Perfil.validado()`. Cambiar IP o DNS necesita administrador.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

from .perfiles import Perfil, validar_ipv4

ES_WINDOWS = sys.platform == "win32"
_SIN_VENTANA = 0x08000000 if ES_WINDOWS else 0  # CREATE_NO_WINDOW


def es_administrador() -> bool:
    if not ES_WINDOWS:
        return hasattr(os, "geteuid") and os.geteuid() == 0
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (OSError, AttributeError):
        return False


def reiniciar_como_administrador(argumentos: list[str] | None = None) -> bool:
    """Vuelve a abrir la app pidiendo permisos (aviso de UAC). True si Windows lo aceptó."""
    if not ES_WINDOWS:
        return False
    import ctypes
    ejecutable = sys.executable
    if ejecutable.lower().endswith("python.exe"):
        posible = ejecutable[:-10] + "pythonw.exe"
        if os.path.exists(posible):
            ejecutable = posible
    args = subprocess.list2cmdline(argumentos if argumentos is not None else sys.argv)
    r = ctypes.windll.shell32.ShellExecuteW(None, "runas", ejecutable, args, None, 1)
    return int(r) > 32


def _nombre_adaptador(nombre: str) -> str:
    nombre = (nombre or "").strip()
    if not nombre:
        raise ValueError("Elige un adaptador.")
    if any(c in nombre for c in '"\r\n\0'):
        raise ValueError("Nombre de adaptador no válido.")
    return nombre


def comandos_perfil(perfil: Perfil) -> list[list[str]]:
    """Comandos netsh que aplican un perfil. No ejecuta nada (se enseñan antes al usuario)."""
    p = perfil.validado()
    nombre = _nombre_adaptador(p.adaptador)
    base = ["netsh", "interface", "ipv4"]
    cmds: list[list[str]] = []
    if p.dhcp:
        cmds.append(base + ["set", "address", nombre, "dhcp"])
    else:
        cmd = base + ["set", "address", nombre, "static", p.ip, p.mascara]
        if p.puerta_enlace:
            cmd.append(p.puerta_enlace)
        cmds.append(cmd)
    cmds.extend(comandos_dns(nombre, None if p.dns_auto else p.dns))
    return cmds


def comandos_dns(adaptador: str, servidores: list[str] | None) -> list[list[str]]:
    """`servidores=None` vuelve a DNS automático (DHCP); si no, principal y opcional secundario."""
    nombre = _nombre_adaptador(adaptador)
    base = ["netsh", "interface", "ipv4"]
    if not servidores:
        return [base + ["set", "dnsservers", nombre, "dhcp"]]
    dns = [validar_ipv4(s, "DNS") for s in servidores[:2]]
    cmds = [base + ["set", "dnsservers", nombre, "static", dns[0], "primary", "validate=no"]]
    if len(dns) > 1:
        cmds.append(base + ["add", "dnsservers", nombre, dns[1], "index=2", "validate=no"])
    return cmds


COMANDO_VACIAR_DNS = ["ipconfig", "/flushdns"]


def texto_comando(cmd: list[str]) -> str:
    """Cómo se vería en una consola, para enseñárselo al usuario antes de aplicar."""
    return subprocess.list2cmdline(cmd)


def ejecutar(cmd: list[str], tiempo: float = 30) -> tuple[bool, str]:
    """Ejecuta un comando y devuelve (ok, salida). Nunca lanza excepción."""
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=tiempo, creationflags=_SIN_VENTANA,
                           check=False)
    except FileNotFoundError:
        return False, f"No se encontró «{cmd[0]}» en este sistema."
    except subprocess.TimeoutExpired:
        return False, f"«{cmd[0]}» tardó más de {tiempo:.0f} s y se canceló."
    except OSError as e:
        return False, str(e)
    salida = _decodificar(r.stdout) + _decodificar(r.stderr)
    return r.returncode == 0, salida.strip()


def ejecutar_varios(cmds: list[list[str]]) -> tuple[bool, str]:
    """Ejecuta en orden y se para en el primer fallo."""
    registro = []
    for cmd in cmds:
        ok, salida = ejecutar(cmd)
        registro.append(f"> {texto_comando(cmd)}\n{salida or ('OK' if ok else 'ERROR')}")
        if not ok:
            return False, "\n\n".join(registro)
    return True, "\n\n".join(registro)


def _decodificar(datos: bytes) -> str:
    if not datos:
        return ""
    # netsh/ipconfig escriben en la página de códigos OEM de la consola (cp850 en España).
    for codificacion in ("utf-8", "cp850", "cp1252"):
        try:
            return datos.decode(codificacion)
        except UnicodeDecodeError:
            continue
    return datos.decode("latin-1", errors="replace")


_PS_CONFIG = r"""
$ErrorActionPreference = 'SilentlyContinue'
$d = @{}
Get-DnsClientServerAddress -AddressFamily IPv4 | ForEach-Object { $d[$_.InterfaceAlias] = @($_.ServerAddresses) }
$g = @{}
Get-NetRoute -DestinationPrefix '0.0.0.0/0' | Sort-Object RouteMetric | ForEach-Object {
    if (-not $g.ContainsKey($_.InterfaceAlias)) { $g[$_.InterfaceAlias] = $_.NextHop }
}
$h = @{}; Get-NetIPInterface -AddressFamily IPv4 | ForEach-Object { $h[$_.InterfaceAlias] = [string]$_.Dhcp }
@{ dns = $d; gw = $g; dhcp = $h } | ConvertTo-Json -Depth 4 -Compress
"""


def leer_configuracion_ip() -> dict:
    """{'dns': {adaptador: [ips]}, 'gw': {adaptador: ip}, 'dhcp': {adaptador: 'Enabled'}}.

    Solo lectura, sin administrador. Fuera de Windows (o si PowerShell falla) devuelve {}.
    """
    if not ES_WINDOWS:
        return {}
    ok, salida = ejecutar(["powershell", "-NoProfile", "-NonInteractive", "-Command", _PS_CONFIG], 20)
    if not ok or not salida:
        return {}
    return interpretar_configuracion(salida)


def interpretar_configuracion(texto: str) -> dict:
    try:
        datos = json.loads(texto.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {}
    if not isinstance(datos, dict):
        return {}
    resultado: dict = {"dns": {}, "gw": {}, "dhcp": {}}
    for clave in resultado:
        valor = datos.get(clave) or {}
        if not isinstance(valor, dict):
            continue
        for nombre, v in valor.items():
            if clave == "dns":
                lista = v if isinstance(v, list) else [v] if v else []
                resultado["dns"][nombre] = [str(x) for x in lista if x]
            elif clave == "gw":
                resultado["gw"][nombre] = "" if v in (None, "0.0.0.0") else str(v)
            else:
                resultado["dhcp"][nombre] = str(v)
    return resultado
