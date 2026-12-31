@echo off
setlocal
set "GAME=%~dp0prototypes\postoffice-concept\PostOffice"
if not exist "%GAME%\Campaign.cmd" goto incomplete
if not exist "%GAME%\Content\Night\ArchiveShiftTillNightEchoLobbyStudioCampaign.*" goto incomplete
if not exist "%GAME%\Content\Night\MailTray\SM_Cradle.*" goto incomplete
for %%G in ("%GAME%\Content\Night\ArchiveShiftTillNightEchoLobbyStudioCampaign.*" "%GAME%\Content\Night\MailTray\SM_Cradle.*") do if %%~zG LSS 1024 goto incomplete
if /i "%~1"=="--check" (
  echo PostOffice campaign files found.
  exit /b 0
)
call "%GAME%\Campaign.cmd"
exit /b %errorlevel%

:incomplete
echo Oyun dosyalari eksik. Git LFS ile depoyu klonlayin.
echo Klonlanmis depoda "git lfs pull" calistirin ve yeniden deneyin.
pause
exit /b 1
