<!-- © 2026 3spC0d3x · GHOST//IDE -->
<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/banner-movil.svg">
    <img src="assets/banner.svg" alt="network_manager, network manager for Windows" width="100%">
  </picture>
</p>

<p align="center">
  <img alt="python" src="https://img.shields.io/badge/PYTHON-3.10+-2b2b2b?style=for-the-badge&logo=python&logoColor=ffffff&labelColor=000000">
  <img alt="tkinter" src="https://img.shields.io/badge/UI-TKINTER-2b2b2b?style=for-the-badge&labelColor=000000">
  <img alt="windows" src="https://img.shields.io/badge/WINDOWS-10%20%7C%2011-2b2b2b?style=for-the-badge&labelColor=000000">
  <a href="https://github.com/3spC0d3x/network_manager/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/3spC0d3x/network_manager/ci.yml?branch=main&label=TESTS&style=for-the-badge&labelColor=000000&color=2b2b2b"></a>
  <a href="https://github.com/3spC0d3x/network_manager/actions/workflows/codeql.yml"><img alt="codeql" src="https://img.shields.io/github/actions/workflow/status/3spC0d3x/network_manager/codeql.yml?branch=main&label=CODEQL&style=for-the-badge&labelColor=000000&color=2b2b2b"></a>
</p>

<p align="center"><b>English</b> · <a href="README.es.md">Español</a></p>

<p align="center"><code>// Desktop network manager for Windows · Python + Tkinter //</code></p>

---

A desktop tool to **see and change your network in one place**: real adapters, live traffic,
saved IP profiles, DNS switching with a speed test, diagnostics and open ports.
No telemetry, no accounts, nothing leaves your PC except the tests you run.

## Features

| Section | What you get |
|---|---|
| **Overview** | Main connection (IP, router, DNS, link speed), live download/upload in Mbps, 60-second traffic graph per adapter, one-click Internet check. |
| **Adapters** | Every network card with IPv4/mask, router, DNS, MAC, link speed and DHCP. Virtual adapters (VPN, WSL, Hyper-V…) hidden by default. Copyable details. |
| **Profiles** | Save static-IP or DHCP configurations with DNS and apply them to the PC. The exact `netsh` commands are shown before anything runs. Copy the current adapter config into a profile. |
| **DNS** | Speed-test Cloudflare, Google, Quad9 and AdGuard (direct UDP/53 query), switch the adapter's DNS, go back to automatic, flush the DNS cache. |
| **Diagnostics** | Ping with average, jitter and loss (parses Windows output in Spanish and English), DNS resolution, TCP port test, quick buttons for router / Cloudflare / Google. |
| **Connections** | Listening ports and active connections with the owning process, with a filter. |
| **Styles** | Switchable themes (GHOST//IDE and MONO built in). Reads the shared `_estilos` folder, so new styles show up automatically. |

### Safety

- Reading everything works **without admin rights**. Only applying IP/DNS changes needs them; the app offers to reopen itself elevated (UAC).
- Every value is validated (IPv4, mask, gateway inside the subnet, adapter name) and commands run as argument lists, never through a shell.
- Profiles and settings are stored in `%APPDATA%\NetworkManager` with atomic writes; a corrupted file is kept as `.danado` instead of being overwritten.

## How to use it

1. Install **Python 3.10+** from [python.org](https://www.python.org/downloads/) (includes Tkinter).
2. Double-click **`start.bat`**: it installs [`psutil`](https://pypi.org/project/psutil/) if missing and opens the window.
   Or manually: `pip install -r requirements.txt` then `python network_manager.py`.

### Command line

```bash
python network_manager.py --listar            # physical adapters: IP, router, DNS
python network_manager.py --listar --json     # same, as JSON (add --todos for virtual ones)
python network_manager.py --version
```

### Styles

The style picker is in the top-right corner and your choice is remembered. Styles are JSON files
(`{"id", "nombre", "tokens": {fondo, panel, texto, acento, …}}`) looked up in this order:

1. the folder in the `GHOST_ESTILOS` environment variable,
2. `../_estilos` next to the app folder (shared by all my apps),
3. the bundled [`estilos/`](estilos) copy.

## Project layout

```
network_manager.py     entry point (window or CLI)
netmanager/
  red.py               adapters, traffic meter, connections (psutil)
  perfiles.py          profile model, validation, JSON storage
  windows.py           netsh/ipconfig commands, admin check, IP config reader
  diagnostico.py       ping parsing, DNS query, TCP port test
  estilos.py           style loading (shared _estilos contract)
  gui/                 Tkinter window, sections, theme, widgets
estilos/               bundled styles
tests/                 unit tests
```

## Tests

```bash
python -m unittest discover -s tests -v
ruff check .
```

They run on **GitHub Actions** (Windows with Python 3.10 and 3.13, Linux) on every change; on Windows the
window is also opened with every style and section. **CodeQL** scans the code. History in [CHANGELOG.md](CHANGELOG.md).

---

<p align="center"><sub><code>© 2026 3spC0d3x</code></sub></p>
