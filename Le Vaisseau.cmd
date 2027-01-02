@echo off
setlocal
cd /d "%~dp0"
py -3.12 -V >nul 2>nul
if errorlevel 1 goto python
py -3.12 -m vaisseau %*
goto fin
:python
python -c "import sys; sys.exit(sys.version_info < (3,12))" >nul 2>nul
if errorlevel 1 (
  echo Installez Python 3.12 puis relancez Le Vaisseau.
  pause
  exit /b 1
)
python -m vaisseau %*
:fin
set "resultat=%errorlevel%"
if not "%resultat%"=="0" pause
exit /b %resultat%
