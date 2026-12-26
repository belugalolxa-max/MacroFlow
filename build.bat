@echo off
cd /d %~dp0
python -m PyInstaller --noconsole --onefile --icon "assets\icon.ico" --add-data "assets;assets" --collect-all winocr --name MacroFlow main.py
pause
