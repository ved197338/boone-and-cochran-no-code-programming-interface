@echo off
setlocal enabledelayedexpansion
title Boone and Cochran — One-Click Windows Installer

echo ============================================================
echo  Boone and Cochran — No-Code Programming Interface Installer
echo ============================================================
echo.

cd /d "%~dp0"

where python >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python 3.10+ is not installed or not on PATH.
    echo Opening https://www.python.org/downloads/windows/ ...
    start https://www.python.org/downloads/windows/
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating virtual environment...
    python -m venv .venv
)

echo [2/3] Installing dependencies and CLI...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\pip.exe" install -r requirements.txt
".venv\Scripts\pip.exe" install --no-deps -e .

echo [3/3] Creating run_windows.bat and Desktop shortcut...
(
echo @echo off
echo cd /d "%%~dp0"
echo ".venv\Scripts\python.exe" app.py
) > run_windows.bat

powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\Boone and Cochran.lnk'); $s.TargetPath = '%~dp0run_windows.bat'; $s.WorkingDirectory = '%~dp0'; $s.Save()"

echo.
echo Installation complete!
echo  - Launch Desktop App : Double-click "Boone and Cochran" on Desktop or run_windows.bat
echo  - Use CLI            : .venv\Scripts\boone-cochran.exe --help
echo.
pause

