<!-- © 2026 3spC0d3x · GHOST//IDE -->
<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/banner-movil.es.svg">
    <img src="assets/banner.es.svg" alt="network_manager, gestor de red para Windows" width="100%">
  </picture>
</p>

<p align="center">
  <img alt="python" src="https://img.shields.io/badge/PYTHON-3.10+-2b2b2b?style=for-the-badge&logo=python&logoColor=ffffff&labelColor=000000">
  <img alt="tkinter" src="https://img.shields.io/badge/UI-TKINTER-2b2b2b?style=for-the-badge&labelColor=000000">
  <img alt="windows" src="https://img.shields.io/badge/WINDOWS-10%20%7C%2011-2b2b2b?style=for-the-badge&labelColor=000000">
  <a href="https://github.com/3spC0d3x/network_manager/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/3spC0d3x/network_manager/ci.yml?branch=main&label=TESTS&style=for-the-badge&labelColor=000000&color=2b2b2b"></a>
  <a href="https://github.com/3spC0d3x/network_manager/actions/workflows/codeql.yml"><img alt="codeql" src="https://img.shields.io/github/actions/workflow/status/3spC0d3x/network_manager/codeql.yml?branch=main&label=CODEQL&style=for-the-badge&labelColor=000000&color=2b2b2b"></a>
</p>

<p align="center"><a href="README.md">English</a> · <b>Español</b></p>

<p align="center"><code>// Gestor de red de escritorio para Windows · Python + Tkinter //</code></p>

---

Una herramienta de escritorio para **ver y cambiar tu red en un solo sitio**: adaptadores reales,
tráfico en vivo, perfiles de IP guardados, cambio de DNS con prueba de velocidad, diagnóstico y
puertos abiertos. Sin telemetría ni cuentas: no sale nada de tu PC salvo las pruebas que lances tú.

## Qué hace

| Sección | Qué tienes |
|---|---|
| **Resumen** | Conexión principal (IP, router, DNS, velocidad de enlace), bajada/subida en vivo en Mbps, gráfica de 60 s por adaptador y «Comprobar Internet». |
| **Adaptadores** | Todas las tarjetas con IPv4/máscara, router, DNS, MAC, velocidad y DHCP. Los virtuales (VPN, WSL, Hyper-V…) ocultos por defecto. Detalle copiable. |
| **Perfiles** | Guarda configuraciones de IP fija o DHCP con DNS y aplícalas al equipo. Antes de ejecutar nada enseña los comandos `netsh` exactos. Copia la configuración actual del adaptador. |
| **DNS** | Compara la velocidad de Cloudflare, Google, Quad9 y AdGuard (consulta directa UDP/53), cambia el DNS del adaptador, vuelve a automático y vacía la caché. |
| **Diagnóstico** | Ping con media, jitter y pérdida (entiende Windows en español e inglés), resolución DNS, prueba de puertos TCP y botones rápidos (router, Cloudflare, Google). |
| **Conexiones** | Puertos en escucha y conexiones activas con el programa dueño, con filtro. |
| **Estilos** | Temas seleccionables (GHOST//IDE y MONO de serie). Lee la carpeta común `_estilos`, así que los estilos nuevos aparecen solos. |

### Seguridad

- Ver todo funciona **sin administrador**. Solo aplicar IP o DNS lo necesita; la app se ofrece a reabrirse con permisos (UAC).
- Todo se valida (IPv4, máscara, router dentro de la subred, nombre del adaptador) y los comandos se ejecutan como lista de argumentos, nunca a través de una consola.
- Perfiles y ajustes se guardan en `%APPDATA%\NetworkManager` con escritura atómica; si un archivo se daña se conserva como `.danado` en vez de sobrescribirlo.

## Cómo usarlo

1. Instala **Python 3.10+** desde [python.org](https://www.python.org/downloads/) (incluye Tkinter).
2. Doble clic en **`start.bat`**: instala [`psutil`](https://pypi.org/project/psutil/) si falta y abre la ventana.
   O a mano: `pip install -r requirements.txt` y luego `python network_manager.py`.

### Línea de comandos

```bash
python network_manager.py --listar            # adaptadores físicos: IP, router, DNS
python network_manager.py --listar --json     # lo mismo en JSON (--todos incluye los virtuales)
python network_manager.py --version
```

### Estilos

El selector está arriba a la derecha y recuerda lo que elijas. Los estilos son JSON
(`{"id", "nombre", "tokens": {fondo, panel, texto, acento, …}}`) y se buscan en este orden:

1. la carpeta de la variable de entorno `GHOST_ESTILOS`,
2. `../_estilos` junto a la carpeta de la app (común a todas mis apps),
3. la copia incluida en [`estilos/`](estilos).

## Estructura

```
network_manager.py     punto de entrada (ventana o línea de comandos)
netmanager/
  red.py               adaptadores, medidor de tráfico, conexiones (psutil)
  perfiles.py          perfiles, validación y guardado en JSON
  windows.py           comandos netsh/ipconfig, permisos, lectura de router y DNS
  diagnostico.py       ping, consulta DNS, prueba de puertos
  estilos.py           carga de estilos (contrato común _estilos)
  gui/                 ventana Tkinter, secciones, tema y widgets
estilos/               estilos incluidos
tests/                 pruebas
```

## Pruebas

```bash
python -m unittest discover -s tests -v
ruff check .
```

Se ejecutan en **GitHub Actions** (Windows con Python 3.10 y 3.13, y Linux) en cada cambio; en Windows además
se abre la ventana con cada estilo y sección. **CodeQL** analiza el código. Historial en [CHANGELOG.md](CHANGELOG.md).

---

<p align="center"><sub><code>© 2026 3spC0d3x</code></sub></p>
