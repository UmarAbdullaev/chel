@echo off
rem Deletes what Chel knows: your name, her memories, the chat, her mood and the logs. Her downloaded parts stay.
setlocal
cd /d "%~dp0"
title Make Chel forget
if not exist code\chel.py goto wrong
powershell -NoProfile -Command "$m = $null; exit [int][Threading.Mutex]::TryOpenExisting('Chel is running', [ref]$m)"
if errorlevel 1 goto running

echo This deletes everything Chel knows about you:
echo your name, her memories, the chat, her mood, her timers and the logs.
echo You can't get it back. Her downloaded parts stay.
echo.
choice /c YN /n /m "Delete it? [Y/N] "
if errorlevel 2 goto nothing
del /q memory*.json chat*.json voices*.json feelings.json alarms.json *.json.new 2>nul
if exist logs rd /s /q logs

echo.
choice /c YN /n /m "Also put her settings back to normal (size, place, voice, components)? [Y/N] "
if not errorlevel 2 del /q settings.json 2>nul
if exist settings.json powershell -NoProfile -Command "$s = Get-Content settings.json -Raw | ConvertFrom-Json; $s.name = ''; [IO.File]::WriteAllText((Resolve-Path settings.json), ($s | ConvertTo-Json -Depth 5))"

echo.
for %%f in (memory*.json chat*.json voices*.json feelings.json alarms.json) do if exist "%%f" goto left
if exist logs goto left
echo Done. The next time you start her, she doesn't know you.
pause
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
