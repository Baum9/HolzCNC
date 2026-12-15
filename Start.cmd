@echo off
pushd "%~dp0"
".venv\Scripts\python.exe" main.py
if errorlevel 1 pause
popd
