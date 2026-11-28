param(
    [switch]$Clean
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

if ($Clean) {
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue build, dist, assets\applock.ico
}

Write-Host "[1/3] Generating multi-resolution assets\applock.ico..." -ForegroundColor Cyan
python main.py --generate-icon "assets\applock.ico"

Write-Host "[2/3] Verifying PyInstaller is installed..." -ForegroundColor Cyan
python -m PyInstaller --version | Out-Null

Write-Host "[3/3] Building standalone SimpleAppLock.exe..." -ForegroundColor Cyan
python -m PyInstaller --noconfirm --clean SimpleAppLock.spec

Write-Host "`nBuild complete: $ProjectRoot\dist\SimpleAppLock.exe" -ForegroundColor Green
