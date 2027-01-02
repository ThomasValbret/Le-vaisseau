@echo off
setlocal
cd /d "%~dp0"
for %%D in ("%ProgramFiles%" "%ProgramFiles(x86)%" "%LocalAppData%") do (
  if not defined VAISSEAU_CHROMIUM if exist "%%~D\Google\Chrome\Application\chrome.exe" set "VAISSEAU_CHROMIUM=%%~D\Google\Chrome\Application\chrome.exe"
  if not defined VAISSEAU_CHROMIUM if exist "%%~D\Microsoft\Edge\Application\msedge.exe" set "VAISSEAU_CHROMIUM=%%~D\Microsoft\Edge\Application\msedge.exe"
)
call Lancer.cmd --client bureau --port 0 %*
