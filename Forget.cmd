@echo off
rem Deletes what Chel knows: your name, her memories, the chat, her mood, the shelf, the clipboard history and the logs.
rem Her downloaded parts stay. Her files are in %LOCALAPPDATA%\Chel (see code\home.py); older ones were next to her code.
setlocal
cd /d "%~dp0"
title Make Chel forget
if not exist code\chel.py goto wrong
set "DATA=%CHEL_HOME%"
if not defined DATA set "DATA=%LOCALAPPDATA%\Chel"
powershell -NoProfile -Command "$m = $null; exit [int][Threading.Mutex]::TryOpenExisting('Chel is running', [ref]$m)"
if errorlevel 1 goto running

echo This deletes everything Chel knows about you:
echo your name, her memories, the chat, her mood, her timers, the shelf,
echo the clipboard history, the calendar she read last and the logs.
echo You can't get it back. Her downloaded parts and your Google sign-in stay.
echo.
choice /c YN /n /m "Delete it? [Y/N] "
if errorlevel 2 goto nothing
call :forget "%~dp0"
if exist "%DATA%" call :forget "%DATA%"

echo.
choice /c YN /n /m "Also put her settings back to normal (size, place, voice, components)? [Y/N] "
if not errorlevel 2 (
    del /q "%~dp0settings.json" 2>nul
    del /q "%DATA%\settings.json" 2>nul
)
for %%s in ("%~dp0settings.json" "%DATA%\settings.json") do if exist %%s powershell -NoProfile -Command "$f = '%%~s'; $s = Get-Content -LiteralPath $f -Raw | ConvertFrom-Json; $s.name = ''; [IO.File]::WriteAllText($f, ($s | ConvertTo-Json -Depth 5))"

echo.
for %%d in ("%~dp0" "%DATA%\") do (
    for %%f in (memory.json chat.json feelings.json alarms.json shelf.json clipboard.dat calendar.json) do if exist "%%~d%%f" goto left
    if exist "%%~dlogs" goto left
)
echo Done. The next time you start her, she doesn't know you.
pause
exit /b 0

:forget
pushd "%~1"
del /q memory*.json chat*.json voices*.json feelings.json alarms.json shelf.json clipboard.dat calendar.json *.json.new 2>nul
if exist logs rd /s /q logs
popd
exit /b 0

:left
echo Some files could not be deleted. Is something using them?
pause
exit /b 1

:running
echo Chel is running, so she would save everything again. Quit her first (Settings, Quit Chel), then start this again.
pause
exit /b 1

:nothing
echo Nothing was deleted.
pause
exit /b 0

:wrong
echo This file has to be in Chel's folder.
pause
exit /b 1
