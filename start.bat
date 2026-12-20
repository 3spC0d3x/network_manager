@echo off
rem Network Manager: instala la dependencia (psutil) si falta y abre la ventana sin consola.
cd /d "%~dp0"
python -c "import psutil" 2>nul || python -m pip install --quiet --disable-pip-version-check -r requirements.txt
start "" pythonw network_manager.py
