# Cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); versiones según [SemVer](https://semver.org/lang/es/).

## [Sin publicar]

### Añadido
- README en inglés (la versión en español pasa a `README.es.md`).
- Análisis de seguridad con CodeQL y avisos de Dependabot para las dependencias.
- Quita del repositorio los `__pycache__` que se habían subido y los ignora en `.gitignore`.

## [1.0.1] - 2026-12-16

### Corregido
- `requirements.txt` pedía `tkinter==8.6`, que no existe en PyPI, y `start.bat` fallaba al instalar. Ahora solo pide `psutil` (tkinter ya viene con Python).

### Añadido
- 6 pruebas de la lógica (`tests/`) y GitHub Actions en Windows y Linux, con insignia en el README.

## [1.0.0] - 2023

### Añadido
- Primera versión: ventana Tkinter con lista de redes, añadir red, cambio de DNS (dentro de la app) y uso de red en vivo con `psutil`.

[Sin publicar]: https://github.com/3spC0d3x/network_manager/compare/v1.0.1...HEAD
[1.0.1]: https://github.com/3spC0d3x/network_manager/releases/tag/v1.0.1
[1.0.0]: https://github.com/3spC0d3x/network_manager/releases/tag/v1.0.0
