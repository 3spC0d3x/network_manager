<!-- © 2026 3spC0d3x · GHOST//IDE -->
<h1 align="center">▸ network_manager</h1>

<p align="center">
  <img alt="python" src="https://img.shields.io/badge/PYTHON-3.x-55f6ff?style=for-the-badge&logo=python&logoColor=55f6ff&labelColor=0a0c12">
  <img alt="tkinter" src="https://img.shields.io/badge/UI-TKINTER-ff405c?style=for-the-badge&labelColor=0a0c12">
  <img alt="windows" src="https://img.shields.io/badge/WINDOWS-f5e642?style=for-the-badge&labelColor=0a0c12">
  <a href="https://github.com/3spC0d3x/network_manager/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/3spC0d3x/network_manager/ci.yml?branch=main&label=TESTS&style=for-the-badge&labelColor=0a0c12"></a>
  <a href="https://github.com/3spC0d3x/network_manager/actions/workflows/codeql.yml"><img alt="codeql" src="https://img.shields.io/github/actions/workflow/status/3spC0d3x/network_manager/codeql.yml?branch=main&label=CODEQL&style=for-the-badge&labelColor=0a0c12"></a>
</p>

<p align="center"><a href="README.md">English</a> · <b>Español</b></p>

<p align="center"><code>// Gestor de red de escritorio · Python + Tkinter //</code></p>

---

Aplicación de escritorio sencilla en **Python/Tkinter** para tener a mano tus
redes y ver el tráfico en vivo. Uno de mis primeros proyectos con interfaz
gráfica.

## Qué hace

- **Lista de redes** guardadas (nombre → IP) con selector desplegable.
- **Añadir red** nueva desde la propia ventana.
- **Cambiar DNS** con un diálogo rápido.
- **Uso de red en vivo**: bytes enviados / recibidos mediante [`psutil`](https://pypi.org/project/psutil/).

> Nota: la selección de red y el cambio de DNS se gestionan dentro de la app
> (demostración). No reconfiguran el sistema operativo.

## Cómo se usa

1. Instala Python 3 (ya trae `tkinter`).
2. Instala la dependencia: `pip install -r requirements.txt` (solo `psutil`).
3. Abre la app: `python network_manager.py`, o doble clic en `start.bat` en Windows (hace los dos pasos).
4. Elige una red en el desplegable y pulsa **Change Network**; **Add Network** añade una nueva, **Change DNS**
   cambia el DNS de la app y abajo ves los bytes enviados y recibidos, actualizados cada segundo.

## Pruebas

```bash
python -m unittest discover -s tests -v
```

Se ejecutan solas en **GitHub Actions** (Windows y Linux) con cada cambio. Historial en [CHANGELOG.md](CHANGELOG.md).

---

<p align="center"><sub><code>GHOST//IDE · 3spC0d3x</code></sub></p>
