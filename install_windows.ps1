<#
.SYNOPSIS
One-click Windows downloader & installer for Boone and Cochran — No-Code Programming Interface.
Works both when run via `irm ... | iex` and when executed locally from disk.
#>
$ErrorActionPreference = "Stop"

$RepoZip = "https://github.com/ved197338/boone-and-cochran-no-code-programming-interface/archive/refs/heads/main.zip"
$InstallDir = Join-Path $env:USERPROFILE "boone-and-cochran-no-code-programming-interface"

$ScriptDir = $PSScriptRoot
if ([string]::IsNullOrWhiteSpace($ScriptDir)) {
    $ScriptDir = (Get-Location).Path
}

$LocalApp = Join-Path $ScriptDir "app.py"
if (-not (Test-Path -LiteralPath $LocalApp)) {
    Write-Host "Downloading Boone and Cochran from GitHub..." -ForegroundColor Cyan
    $ZipPath = Join-Path $env:TEMP "boone-cochran-main.zip"
    $ExtractTmp = Join-Path $env:TEMP "boone-cochran-extract"

    if (Test-Path -LiteralPath $ZipPath) { Remove-Item -LiteralPath $ZipPath -Force }
    if (Test-Path -LiteralPath $ExtractTmp) { Remove-Item -LiteralPath $ExtractTmp -Recurse -Force }

    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri $RepoZip -OutFile $ZipPath -UseBasicParsing
    Expand-Archive -Path $ZipPath -DestinationPath $ExtractTmp -Force

    $ExtractedFolder = Get-ChildItem -LiteralPath $ExtractTmp -Directory | Select-Object -First 1
    if ($null -eq $ExtractedFolder) {
        throw "Failed to extract repository archive."
    }

    if (Test-Path -LiteralPath $InstallDir) {
        Remove-Item -LiteralPath $InstallDir -Recurse -Force
    }
    Move-Item -LiteralPath $ExtractedFolder.FullName -Destination $InstallDir

    Remove-Item -LiteralPath $ZipPath -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $ExtractTmp -Recurse -Force -ErrorAction SilentlyContinue

    Set-Location -LiteralPath $InstallDir
} else {
    Set-Location -LiteralPath $ScriptDir
}

$env:BOONE_NO_PAUSE = "1"
& cmd.exe /c "install_windows.bat"
if ($LASTEXITCODE -ne 0) {
    throw "Windows setup failed with exit code $LASTEXITCODE"
}
Write-Host ""
Write-Host "Ready! Double-click 'Boone and Cochran' on your Desktop to launch." -ForegroundColor Green
