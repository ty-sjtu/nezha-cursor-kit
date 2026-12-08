@echo off
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0theme.ps1" -Mode Install
if errorlevel 1 pause
