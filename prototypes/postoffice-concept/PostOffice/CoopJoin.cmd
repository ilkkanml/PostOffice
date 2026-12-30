@rem PROTOTYPE - NOT FOR PRODUCTION
@echo off
setlocal
powershell.exe -NoLogo -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0Coop.ps1" -Role Guest
if errorlevel 1 (
  pause
  exit /b 1
)
