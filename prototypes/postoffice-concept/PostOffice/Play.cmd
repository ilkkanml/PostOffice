@rem PROTOTYPE - NOT FOR PRODUCTION
@rem Question: Can players take and peel five stamps by hand?
@rem Date: 2026-12-28
@echo off
setlocal
if not defined UE_58_ROOT set "UE_58_ROOT=%ProgramFiles%\Epic Games\UE_5.8"
set "EDITOR=%UE_58_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe"
if not exist "%EDITOR%" (
  echo Set UE_58_ROOT to the folder containing UE 5.8's Engine directory.
  pause
  exit /b 1
)
start "" "%EDITOR%" "%~dp0PostOffice.uproject" "/Game/Postal/SortingRoomTrial" -PostTrial -game -windowed -ResX=1280 -ResY=720 -NoSplash -NoLiveCoding -NoP4
