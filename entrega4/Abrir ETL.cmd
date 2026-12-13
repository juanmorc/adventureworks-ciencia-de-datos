@echo off
setlocal
if exist "%~dp0..\.tmp\aw_drivers" set "PYTHONPATH=%~dp0..\.tmp\aw_drivers;%PYTHONPATH%"
if exist "%LOCALAPPDATA%\Programs\Python\Python314\pythonw.exe" (
    start "" "%LOCALAPPDATA%\Programs\Python\Python314\pythonw.exe" "%~dp0app.py"
) else (
    py -3 "%~dp0app.py"
)
