@echo off
cd /d "%~dp0"
py -3.12 -V >nul 2>nul
if errorlevel 1 goto python
py -3.12 -m vaisseau --client web --port 8760 %*
goto fin
:python
python -c "import sys; sys.exit(sys.version_info < (3,12))" >nul 2>nul
if errorlevel 1 (
  echo Installez Python 3.12 puis relancez Le Vaisseau.
  pause
  exit /b 1
)
python -m vaisseau --client web --port 8760 %*
:fin
if errorlevel 1 pause
