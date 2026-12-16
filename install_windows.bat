@echo off
setlocal enabledelayedexpansion
title Boone and Cochran — Windows Installer

echo ============================================================
echo  Boone and Cochran — No-Code Programming Interface Installer
echo ============================================================
echo.

cd /d "%~dp0"
set "BOONE_DIR=%~dp0"
set "MODEL_URL=https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF/resolve/main/qwen2.5-coder-3b-instruct-q4_k_m.gguf"

echo [1/4] Cleaning older environment and build caches...
if exist ".venv" rmdir /s /q ".venv"
for /d %%D in (build_*) do rmdir /s /q "%%D"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$lnk = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Boone and Cochran.lnk'; if (Test-Path -LiteralPath $lnk) { Remove-Item -LiteralPath $lnk -Force }"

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
    echo [ERROR] Python 3.10+ is required: https://www.python.org/downloads/windows/
    if "%BOONE_NO_PAUSE%"=="" pause
    exit /b 1
)

echo [2/4] Creating clean virtual environment and installing CLI...
%PY_CMD% -m venv .venv
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\pip.exe" install -r requirements.txt
".venv\Scripts\pip.exe" install --no-deps -e .
".venv\Scripts\pip.exe" install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu >nul 2>&1

echo [3/4] Downloading Qwen2.5-Coder-3B-Instruct (Q4_K_M GGUF) model...
if not exist "models" mkdir "models"
if not exist "models\qwen2.5-coder-3b-instruct-q4_k_m.gguf" (
    where curl.exe >nul 2>nul
    if %ERRORLEVEL% EQU 0 (
        curl.exe -fL --progress-bar "%MODEL_URL%" -o "models\qwen2.5-coder-3b-instruct-q4_k_m.gguf"
    ) else (
        powershell -NoProfile -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%MODEL_URL%' -OutFile 'models\qwen2.5-coder-3b-instruct-q4_k_m.gguf' -UseBasicParsing"
    )
)

echo [4/4] Creating run_windows.bat and Desktop shortcut...
(
echo @echo off
echo cd /d "%%~dp0"
echo ".venv\Scripts\python.exe" app.py
) > run_windows.bat

powershell -NoProfile -ExecutionPolicy Bypass -Command "$d = $env:BOONE_DIR.TrimEnd('\'); $ws = New-Object -ComObject WScript.Shell; $desk = [Environment]::GetFolderPath('Desktop'); $s = $ws.CreateShortcut((Join-Path $desk 'Boone and Cochran.lnk')); $s.TargetPath = (Join-Path $d 'run_windows.bat'); $s.WorkingDirectory = $d; $s.Save()"

echo.
echo Installation complete!
if "%BOONE_NO_PAUSE%"=="" pause
