<!-- © 2026 3spC0d3x · GHOST//IDE -->
<h1 align="center">▸ network_manager</h1>

<p align="center">
  <img alt="python" src="https://img.shields.io/badge/PYTHON-3.x-55f6ff?style=for-the-badge&logo=python&logoColor=55f6ff&labelColor=0a0c12">
  <img alt="tkinter" src="https://img.shields.io/badge/UI-TKINTER-ff405c?style=for-the-badge&labelColor=0a0c12">
  <img alt="windows" src="https://img.shields.io/badge/WINDOWS-f5e642?style=for-the-badge&labelColor=0a0c12">
</p>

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

## Requisitos

- Python 3.x (incluye `tkinter`).
- `psutil`:

```bash
pip install psutil
```

## Uso

```bash
python network_manager.py
```

En Windows también puedes ejecutar `start.bat`.

---

<p align="center"><sub><code>GHOST//IDE · 3spC0d3x</code></sub></p>
