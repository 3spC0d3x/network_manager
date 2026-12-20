# Cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); versiones según [SemVer](https://semver.org/lang/es/).

## [Sin publicar]

## [2.0.0] - 2026-12-20

Reescritura completa: de demo a herramienta real de red para Windows.

### Añadido
- **Adaptadores reales**: IP, máscara, router, DNS, MAC, velocidad de enlace y DHCP de cada tarjeta (los virtuales se pueden ocultar). Detalle copiable.
- **Tráfico en vivo** por adaptador o total, en Mbps, con gráfica de los últimos 60 s.
- **Perfiles de red** guardados (IP fija o DHCP + DNS) que se aplican al equipo con `netsh`, enseñando antes los comandos exactos y pidiendo confirmación. Botón para copiar la configuración actual del adaptador.
- **DNS**: comparar la velocidad de Cloudflare, Google, Quad9 y AdGuard (consulta directa UDP 53), cambiar el DNS del adaptador, volver a automático y vaciar la caché.
- **Diagnóstico**: ping con media, jitter y pérdida (entiende la salida de Windows en español e inglés), resolución DNS, prueba de puertos TCP y «Comprobar Internet».
- **Conexiones**: puertos en escucha y conexiones activas con el programa dueño, con filtro.
- **Estilos seleccionables** (GHOST//IDE y MONO de serie) compatibles con la carpeta común `_estilos`: los estilos nuevos que se añadan allí aparecen solos en el selector.
- Aviso de permisos y botón para reabrir como administrador (solo hace falta para cambiar IP o DNS).
- Línea de comandos: `--listar`, `--json`, `--todos`, `--version`.
- 40 pruebas (validación, comandos generados, ping, DNS, estilos, perfiles, ventana), Ruff en CI y Python 3.10 y 3.13.
- README en inglés (la versión en español pasa a `README.es.md`), CodeQL y Dependabot.

### Cambiado
- Código separado en el paquete `netmanager/` (red, perfiles, windows, diagnostico, estilos, gui). `network_manager.py` sigue siendo el que se ejecuta.
- Los datos del usuario se guardan en `%APPDATA%\NetworkManager` (perfiles y ajustes), no junto al programa.
- `start.bat` abre la ventana sin consola y solo instala `psutil` si falta.

### Quitado
- Las redes de ejemplo «Home»/«Work» y el cambio de DNS simulado (no tocaban el sistema).
- `background.png`, que no se usaba, y los `__pycache__` subidos por error.

## [1.0.1] - 2026-12-16

### Corregido
- `requirements.txt` pedía `tkinter==8.6`, que no existe en PyPI, y `start.bat` fallaba al instalar. Ahora solo pide `psutil` (tkinter ya viene con Python).

### Añadido
- 6 pruebas de la lógica (`tests/`) y GitHub Actions en Windows y Linux, con insignia en el README.

## [1.0.0] - 2023

### Añadido
- Primera versión: ventana Tkinter con lista de redes, añadir red, cambio de DNS (dentro de la app) y uso de red en vivo con `psutil`.

[Sin publicar]: https://github.com/3spC0d3x/network_manager/compare/v2.0.0...HEAD
[2.0.0]: https://github.com/3spC0d3x/network_manager/compare/v1.0.1...v2.0.0
[1.0.1]: https://github.com/3spC0d3x/network_manager/releases/tag/v1.0.1
[1.0.0]: https://github.com/3spC0d3x/network_manager/releases/tag/v1.0.0
