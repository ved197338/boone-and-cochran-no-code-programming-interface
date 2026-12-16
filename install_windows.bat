@echo off
setlocal enabledelayedexpansion
title Boone and Cochran — One-Click Windows Installer

echo ============================================================
echo  Boone and Cochran — No-Code Programming Interface Installer
echo ============================================================
echo.

cd /d "%~dp0"
set "BOONE_DIR=%~dp0"

set "PY_CMD="
where python >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set "PY_CMD=python"
) else (
    where py >nul 2>nul
    if %ERRORLEVEL% EQU 0 (
        set "PY_CMD=py -3"
    )
)

if "%PY_CMD%"=="" (
    echo [INFO] Python 3.10+ not found. Attempting install via winget...
    where winget >nul 2>nul
    if %ERRORLEVEL% EQU 0 (
        winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
        set "PY_CMD=py -3"
    )
)

if "%PY_CMD%"=="" (
    echo [ERROR] Python 3.10+ is not installed or not on PATH.
    echo Opening https://www.python.org/downloads/windows/ ...
    start https://www.python.org/downloads/windows/
    if "%BOONE_NO_PAUSE%"=="" pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating virtual environment...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create Python virtual environment.
        if "%BOONE_NO_PAUSE%"=="" pause
        exit /b 1
    )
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

powershell -NoProfile -ExecutionPolicy Bypass -Command "$d = $env:BOONE_DIR.TrimEnd('\'); $ws = New-Object -ComObject WScript.Shell; $desk = [Environment]::GetFolderPath('Desktop'); $s = $ws.CreateShortcut((Join-Path $desk 'Boone and Cochran.lnk')); $s.TargetPath = (Join-Path $d 'run_windows.bat'); $s.WorkingDirectory = $d; $s.Save()"

echo.
echo Installation complete!
echo  - Launch Desktop App : Double-click "Boone and Cochran" on Desktop or run_windows.bat
echo  - Use CLI            : .venv\Scripts\boone-cochran.exe --help
echo.
if "%BOONE_NO_PAUSE%"=="" pause
