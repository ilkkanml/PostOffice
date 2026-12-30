@rem PROTOTYPE - NOT FOR PRODUCTION
@rem Question: Can a full saved shift run in the editor game window without test shortcuts?
@echo off
setlocal
if not defined UE_58_ROOT set "UE_58_ROOT=%ProgramFiles%\Epic Games\UE_5.8"
set "EDITOR=%UE_58_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe"
if not exist "%EDITOR%" (
  echo Unreal Editor 5.8 bulunamadi. UE_58_ROOT konumunu kontrol edin.
  pause
  exit /b 1
)
powershell.exe -NoProfile -Command "if (Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'UnrealEditor.exe' -and $_.CommandLine -match 'ArchiveShiftTillNightEchoLobbyStudioCampaign' -and $_.CommandLine -notmatch '-ShiftTest' }) {exit 2}"
if errorlevel 2 (
  echo PostOffice kampanyasi zaten acik.
  pause
  exit /b 2
)
start "PostOffice - Kampanya" "%EDITOR%" "%~dp0PostOffice.uproject" "/Game/Night/ArchiveShiftTillNightEchoLobbyStudioCampaign" -Campaign -game -PostShift -NightShift -RoomEchoes -LobbyMail -LayeredPaper -HallVisibility -windowed -ResX=1440 -ResY=810 -NoSplash -NoLiveCoding -NoP4 -NoAnalytics -NoAutoReimport -abslog="%~dp0Saved\Logs\CampaignGame.log"
