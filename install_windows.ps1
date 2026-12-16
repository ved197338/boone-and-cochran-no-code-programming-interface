<#
.SYNOPSIS
Pure PowerShell downloader & installer for Boone and Cochran — No-Code Programming Interface.
Requires no manual GitHub browser downloads: deletes older versions, installs app + CLI,
installs prebuilt runtime packages, and downloads the Qwen2.5-Coder-3B-Instruct Q4_K_M GGUF model.
#>
$ErrorActionPreference = "Stop"

$RepoZip = "https://github.com/ved197338/boone-and-cochran-no-code-programming-interface/archive/refs/heads/main.zip"
$ModelUrl = "https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF/resolve/main/qwen2.5-coder-3b-instruct-q4_k_m.gguf"
$InstallDir = Join-Path $env:USERPROFILE "boone-and-cochran-no-code-programming-interface"
$DesktopDir = [Environment]::GetFolderPath("Desktop")
$OldShortcut = Join-Path $DesktopDir "Boone and Cochran.lnk"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " Boone and Cochran — PowerShell Installer (Clean Upgrade)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Remove any older versions before installing the newer version
Write-Host "[1/5] Removing any older installations..."
$OldPaths = @(
    $InstallDir,
    (Join-Path $env:USERPROFILE "boone-and-cochran-nocode"),
    (Join-Path $env:LOCALAPPDATA "boone-cochran"),
    (Join-Path $env:TEMP "boone-cochran-main.zip"),
    (Join-Path $env:TEMP "boone-cochran-extract")
)
foreach ($p in $OldPaths) {
    if (Test-Path -LiteralPath $p) {
        Remove-Item -LiteralPath $p -Recurse -Force -ErrorAction SilentlyContinue
    }
}
if (Test-Path -LiteralPath $OldShortcut) {
    Remove-Item -LiteralPath $OldShortcut -Force -ErrorAction SilentlyContinue
}

# 2. Download source archive directly via PowerShell (no manual GitHub download)
Write-Host "[2/5] Downloading latest Boone and Cochran release via PowerShell..."
$ZipPath = Join-Path $env:TEMP "boone-cochran-main.zip"
$ExtractTmp = Join-Path $env:TEMP "boone-cochran-extract"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Invoke-WebRequest -Uri $RepoZip -OutFile $ZipPath -UseBasicParsing
Expand-Archive -Path $ZipPath -DestinationPath $ExtractTmp -Force

$ExtractedFolder = Get-ChildItem -LiteralPath $ExtractTmp -Directory | Select-Object -First 1
if ($null -eq $ExtractedFolder) {
    throw "Failed to extract downloaded archive."
}
Move-Item -LiteralPath $ExtractedFolder.FullName -Destination $InstallDir
Remove-Item -LiteralPath $ZipPath -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $ExtractTmp -Recurse -Force -ErrorAction SilentlyContinue

Set-Location -LiteralPath $InstallDir

# 3. Ensure Python 3.10+ and create fresh virtual environment
Write-Host "[3/5] Setting up Python environment and CLI..."
$PyCmd = $null
if (Get-Command python -ErrorAction SilentlyContinue) { $PyCmd = "python" }
elseif (Get-Command py -ErrorAction SilentlyContinue) { $PyCmd = "py -3" }
elseif (Get-Command winget -ErrorAction SilentlyContinue) {
    Write-Host "Installing Python 3.12 via winget..."
    winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
    $PyCmd = "py -3"
}
if (-not $PyCmd) {
    throw "Python 3.10+ is required. Install Python from https://www.python.org/downloads/windows/ and re-run."
}

& cmd.exe /c "$PyCmd -m venv .venv"
$VenvPy = Join-Path $InstallDir ".venv\Scripts\python.exe"
$VenvPip = Join-Path $InstallDir ".venv\Scripts\pip.exe"

& $VenvPy -m pip install --upgrade pip
& $VenvPip install -r requirements.txt
& $VenvPip install --no-deps -e .

# Install prebuilt CPU wheel for local Qwen GGUF inference (optional fallback if unavailable)
try {
    & $VenvPip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
} catch {
    Write-Warning "Optional llama-cpp-python wheel skipped; External AI API remains ready in Settings."
}

# 4. Download Qwen2.5-Coder-3B-Instruct Q4_K_M GGUF model
Write-Host "[4/5] Downloading Qwen2.5-Coder-3B-Instruct (Q4_K_M GGUF) model..."
$ModelsDir = Join-Path $InstallDir "models"
New-Item -ItemType Directory -Path $ModelsDir -Force | Out-Null
$ModelDest = Join-Path $ModelsDir "qwen2.5-coder-3b-instruct-q4_k_m.gguf"

if (Get-Command curl.exe -ErrorAction SilentlyContinue) {
    & curl.exe -fL --progress-bar "$ModelUrl" -o "$ModelDest"
} else {
    Invoke-WebRequest -Uri $ModelUrl -OutFile $ModelDest -UseBasicParsing
}

# 5. Create launcher and Desktop shortcut
Write-Host "[5/5] Creating Desktop launcher..."
$RunBat = Join-Path $InstallDir "run_windows.bat"
@"
@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" app.py
"@ | Set-Content -Path $RunBat -Encoding ASCII

$ws = New-Object -ComObject WScript.Shell
$sc = $ws.CreateShortcut($OldShortcut)
$sc.TargetPath = $RunBat
$sc.WorkingDirectory = $InstallDir
$sc.Save()

Write-Host ""
Write-Host "Installation complete!" -ForegroundColor Green
Write-Host "  App Path : $InstallDir"
Write-Host "  Model    : $ModelDest"
Write-Host "  Desktop  : Double-click 'Boone and Cochran' to start."
Write-Host "  CLI      : .\.venv\Scripts\boone-cochran.exe --help"
