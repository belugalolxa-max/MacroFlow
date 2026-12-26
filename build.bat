@echo off
cd /d %~dp0
python -m PyInstaller --noconsole --onefile --icon "assets\icon.ico" --add-data "assets;assets" --add-data "macros\templates;templates" --collect-all winocr --hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32 --name MacroFlow main.py
pause
