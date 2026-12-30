@rem PROTOTYPE - NOT FOR PRODUCTION
@rem Question: Does the arcaded hall lead naturally into the two low archive corridors?
@rem Date: 2026-12-29
@echo off
setlocal
if not defined UE_58_ROOT set "UE_58_ROOT=%ProgramFiles%\Epic Games\UE_5.8"
set "EDITOR=%UE_58_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe"
if not exist "%EDITOR%" (
  echo Set UE_58_ROOT to the folder containing UE 5.8's Engine directory.
  pause
  exit /b 1
)
start "" "%EDITOR%" "%~dp0PostOffice.uproject" "/Game/Night/ArchiveHall" -game -NightWalk -ArchiveWalk -windowed -ResX=1440 -ResY=810 -NoSplash -NoLiveCoding -NoP4 -NoAnalytics
