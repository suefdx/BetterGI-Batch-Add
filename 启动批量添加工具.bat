@echo off
cd /d "%~dp0"
set "PY=C:\Users\10347\AppData\Local\Programs\Python\Python312\python.exe"
if not exist "%PY%" set "PY=python.exe"
"%PY%" "%~dp0bgi_batch.py"
if errorlevel 1 pause
