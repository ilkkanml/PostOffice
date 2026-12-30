@rem PROTOTYPE - NOT FOR PRODUCTION
@rem Question: Can the player move and process mail across 14 connected rooms?
@rem Date: 2026-12-29
@echo off
setlocal
if not defined UE_58_ROOT set "UE_58_ROOT=%ProgramFiles%\Epic Games\UE_5.8"
set "EDITOR=%UE_58_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe"
if not exist "%EDITOR%" (
  echo Unreal Editor 5.8 bulunamadi. UE_58_ROOT konumunu kontrol edin.
  pause
  exit /b 1
)
start "PostOffice - Gece Vardiyasi" "%EDITOR%" "%~dp0PostOffice.uproject" "/Game/Night/ArchiveShiftTillNightEchoLobby" -game -PostShift -NightShift -RoomEchoes -LobbyMail -LayeredPaper -HallVisibility -windowed -ResX=1440 -ResY=810 -NoSplash -NoLiveCoding -NoP4 -NoAnalytics -NoAutoReimport -abslog="%~dp0Saved\Logs\PaperVisitor.log"
