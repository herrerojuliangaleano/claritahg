param(
    [switch]$RecreateVenv
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Backend = Join-Path $Root "backend"
Set-Location $Backend

Write-Host "== Actualizar venv ClaritaHG ==" -ForegroundColor Cyan

try {
    py -3.11 --version | Out-Host
} catch {
    throw "No encontré Python 3.11. Instalalo antes de continuar."
}

if ($RecreateVenv -and (Test-Path ".venv")) {
    Write-Host "Borrando .venv..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force ".venv"
}

if (!(Test-Path ".venv")) {
    Write-Host "Creando .venv con Python 3.11..." -ForegroundColor Cyan
    py -3.11 -m venv .venv
}

$Py = ".\.venv\Scripts\python.exe"
& $Py -m pip install --upgrade pip
& $Py -m pip install -r requirements.txt

if (!(Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
}

& $Py -m app.db_init
& $Py -m app.migrate_db

Write-Host "Venv actualizado y migraciones ejecutadas." -ForegroundColor Green
