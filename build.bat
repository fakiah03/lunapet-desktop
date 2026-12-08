@echo off
setlocal
cd /d "%~dp0"
set "LUNA_PYTHON=python"
if exist ".venv\Scripts\python.exe" set "LUNA_PYTHON=.venv\Scripts\python.exe"
"%LUNA_PYTHON%" -m PyInstaller --noconfirm --onefile --windowed --name LunaForFakiah --icon assets/luna.ico --add-data "assets/luna_base.png;assets" --add-data "assets/animations;assets/animations" --add-data "config/messages.json;config" main.py
exit /b %errorlevel%

