<!-- © 2026 3spC0d3x · GHOST//IDE -->
<h1 align="center">▸ network_manager</h1>

<p align="center">
  <img alt="python" src="https://img.shields.io/badge/PYTHON-3.x-55f6ff?style=for-the-badge&logo=python&logoColor=55f6ff&labelColor=0a0c12">
  <img alt="tkinter" src="https://img.shields.io/badge/UI-TKINTER-ff405c?style=for-the-badge&labelColor=0a0c12">
  <img alt="windows" src="https://img.shields.io/badge/WINDOWS-f5e642?style=for-the-badge&labelColor=0a0c12">
  <a href="https://github.com/3spC0d3x/network_manager/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/3spC0d3x/network_manager/ci.yml?branch=main&label=TESTS&style=for-the-badge&labelColor=0a0c12"></a>
  <a href="https://github.com/3spC0d3x/network_manager/actions/workflows/codeql.yml"><img alt="codeql" src="https://img.shields.io/github/actions/workflow/status/3spC0d3x/network_manager/codeql.yml?branch=main&label=CODEQL&style=for-the-badge&labelColor=0a0c12"></a>
</p>

<p align="center"><b>English</b> · <a href="README.es.md">Español</a></p>

<p align="center"><code>// Desktop network manager · Python + Tkinter //</code></p>

---

A simple **Python/Tkinter** desktop app to keep your networks at hand and watch live traffic.
One of my first projects with a graphical interface.

## What it does

- **List of saved networks** (name → IP) with a dropdown selector.
- **Add a new network** from the window itself.
- **Change DNS** with a quick dialog.
- **Live network usage**: bytes sent / received via [`psutil`](https://pypi.org/project/psutil/).

> Note: network selection and DNS changes are handled inside the app (a demo).
> They do not reconfigure the operating system.

## How to use it

1. Install Python 3 (it already includes `tkinter`).
2. Install the dependency: `pip install -r requirements.txt` (only `psutil`).
3. Open the app: `python network_manager.py`, or double-click `start.bat` on Windows (does both steps).
4. Pick a network in the dropdown and press **Change Network**; **Add Network** adds a new one, **Change DNS**
   changes the app's DNS, and at the bottom you see bytes sent and received, updated every second.

## Tests

```bash
python -m unittest discover -s tests -v
```

They run automatically on **GitHub Actions** (Windows and Linux) on every change, and **CodeQL** scans the code. History in [CHANGELOG.md](CHANGELOG.md).

---

<p align="center"><sub><code>GHOST//IDE · 3spC0d3x</code></sub></p>
