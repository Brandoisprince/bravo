# BRAVO one-line installer for Windows. In PowerShell:
#   irm https://raw.githubusercontent.com/Brandoisprince/bravo/main/install.ps1 | iex
# Installs Python if missing (winget), downloads the newest BRAVO installer from GitHub, runs it.
$ErrorActionPreference = "Stop"
Write-Host ""
Write-Host "  BRAVO - private AI lab - installer" -ForegroundColor Cyan
Write-Host ""
function Has($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }
if (-not (Has "py")) {
    Write-Host "Python not found. Installing Python 3.12 (a few minutes)..." -ForegroundColor Yellow
    if (-not (Has "winget")) { Write-Host "Install Python from https://www.python.org/downloads/ then run this again."; return }
    winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "User") + ";" + [Environment]::GetEnvironmentVariable("Path", "Machine")
}
$dst = Join-Path $env:TEMP "BRAVO-install-latest.py"
Write-Host "Downloading the newest BRAVO..."
Invoke-WebRequest -UseBasicParsing "https://raw.githubusercontent.com/Brandoisprince/bravo/main/updates/BRAVO-install-latest.py" -OutFile $dst
if (Has "py") { py $dst } else { python $dst }
