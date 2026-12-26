@echo off
cd /d %~dp0
pip install -r requirements.txt
pip install -r requirements-ocr.txt
python main.py
pause
