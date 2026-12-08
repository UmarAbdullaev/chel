@echo off
rem Starts Chel. The first time, and after an update, it also gets the Python packages she needs.
rem "Chel.cmd debug" keeps this window open, so you can read along.
setlocal
cd /d "%~dp0"
title Chel
if exist ".venv\Scripts\python.exe" goto packages

set "PY="
for %%v in (3.12 3.13) do if not defined PY py -%%v -c "" >nul 2>&1 && set "PY=py -%%v"
if not defined PY python -c "import sys; sys.exit(not (3, 12) <= sys.version_info[:2] <= (3, 13))" >nul 2>&1 && set "PY=python"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe""
if defined PY goto make

echo Chel needs Python 3.12, and it is not on this PC.
where winget >nul 2>&1 || goto nopython
choice /c YN /m "Install it now"
if errorlevel 2 goto nopython
winget install --id Python.Python.3.12 -e --scope user --accept-package-agreements --accept-source-agreements
if not exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" goto nopython
set "PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe""

:make
echo Preparing Chel. This is only needed once.
%PY% -m venv .venv || goto failed

:packages
fc /b requirements.txt .venv\installed.txt >nul 2>&1 && goto start
echo Getting the Python packages...
.venv\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements.txt || goto failed
copy /y requirements.txt .venv\installed.txt >nul

:start
if /i "%~1"=="debug" (
    .venv\Scripts\python.exe code\chel.py
    pause
    exit /b
)
start "" .venv\Scripts\pythonw.exe code\chel.py
exit /b 0

:nopython
echo Get Python 3.12 from https://www.python.org/downloads/ and then start Chel.cmd again.
pause
exit /b 1

:failed
echo.
echo That did not work. The lines above say why. Check your internet connection and start Chel.cmd again.
pause
exit /b 1
