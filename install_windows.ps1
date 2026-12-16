<#
.SYNOPSIS
One-click Windows installer (and optional remote downloader) for Boone and Cochran.
#>
$ErrorActionPreference = "Stop"

$RepoZip = "https://github.com/ved197338/boone-and-cochran-no-code-programming-interface/archive/refs/heads/main.zip"
$InstallDir = Join-Path $env:USERPROFILE "boone-and-cochran-no-code-programming-interface"

if (-not (Test-Path (Join-Path $PSScriptRoot "app.py"))) {
    Write-Host "Downloading Boone and Cochran from GitHub..."
    $ZipPath = Join-Path $env:TEMP "boone-cochran.zip"
    Invoke-WebRequest -Uri $RepoZip -OutFile $ZipPath
    if (Test-Path $InstallDir) { Remove-Item -Recurse -Force $InstallDir }
    Expand-Archive -Path $ZipPath -DestinationPath $env:USERPROFILE -Force
    Rename-Item -Path (Join-Path $env:USERPROFILE "boone-and-cochran-no-code-programming-interface-main") -NewName "boone-and-cochran-no-code-programming-interface"
    Remove-Item $ZipPath -Force
    Set-Location $InstallDir
} else {
    Set-Location $PSScriptRoot
}

& cmd /c "install_windows.bat"

