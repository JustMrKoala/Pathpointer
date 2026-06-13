@echo off
cd /d "%~dp0"
python pathpointer.py
if errorlevel 1 pause