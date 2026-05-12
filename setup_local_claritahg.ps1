param(
    [string]$FrontendUrl = "https://claritahg-frontend.onrender.com",
    [string]$NgrokUrl = "https://claritahg.ngrok.app",
    [int]$BackendPort = 8010,
    [switch]$RecreateVenv
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Backend = Join-Path $Root "backend"
$PythonLauncher = "py"

Write-Host "== ClaritaHG Sodera - Setup local ==" -ForegroundColor Cyan
Write-Host "Root: $Root"
Write-Host "Backend: $Backend"
Write-Host "Puerto backend: $BackendPort"
Write-Host "Ngrok: $NgrokUrl"
Write-Host "Frontend: $FrontendUrl"

Set-Location $Backend

try {
    & $PythonLauncher -3.11 --version | Out-Host
} catch {
    throw "No encontré Python 3.11. Instalalo y volvé a correr este script."
}

if ($RecreateVenv -and (Test-Path ".venv")) {
    Write-Host "Borrando .venv anterior..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force ".venv"
}

if (!(Test-Path ".venv")) {
    Write-Host "Creando .venv con Python 3.11..." -ForegroundColor Cyan
    & $PythonLauncher -3.11 -m venv .venv
}

$Py = Join-Path $Backend ".venv\Scripts\python.exe"

Write-Host "Actualizando pip..." -ForegroundColor Cyan
& $Py -m pip install --upgrade pip

Write-Host "Instalando/actualizando dependencias desde requirements.txt..." -ForegroundColor Cyan
& $Py -m pip install -r requirements.txt

if (!(Test-Path ".env")) {
    Write-Host "Creando .env desde .env.example..." -ForegroundColor Cyan
    Copy-Item ".env.example" ".env"
}

$EnvPath = Join-Path $Backend ".env"
$EnvText = Get-Content $EnvPath -Raw

function Set-EnvLine([string]$Text, [string]$Key, [string]$Value) {
    $Pattern = "(?m)^$([regex]::Escape($Key))=.*$"
    $Line = "$Key=$Value"
    if ($Text -match $Pattern) {
        return [regex]::Replace($Text, $Pattern, $Line)
    }
    if (!$Text.EndsWith("`n")) { $Text += "`n" }
    return $Text + $Line + "`n"
}

$CorsOrigins = "$FrontendUrl,$NgrokUrl,http://localhost:5173,http://127.0.0.1:5173,http://localhost:$BackendPort,http://127.0.0.1:$BackendPort"
$EnvText = Set-EnvLine $EnvText "APP_NAME" "ClaritaHG Sodera"
$EnvText = Set-EnvLine $EnvText "ENV" "local"
$EnvText = Set-EnvLine $EnvText "APP_ENABLED" "true"
$EnvText = Set-EnvLine $EnvText "PUBLIC_BACKEND_URL" $NgrokUrl
$EnvText = Set-EnvLine $EnvText "CORS_ALLOW_ALL" "false"
$EnvText = Set-EnvLine $EnvText "CORS_ORIGINS" $CorsOrigins
$EnvText = Set-EnvLine $EnvText "STORAGE_DIR" "./storage"
$EnvText = Set-EnvLine $EnvText "DATABASE_URL" "sqlite:///./storage/sodera.sqlite3"
$EnvText = Set-EnvLine $EnvText "GOOGLE_CREDENTIALS_FILE" "./storage/private/google_oauth_client.json"
$EnvText = Set-EnvLine $EnvText "GOOGLE_TOKEN_FILE" "./storage/private/google_token.json"
Set-Content -Path $EnvPath -Value $EnvText -Encoding UTF8

New-Item -ItemType Directory -Force -Path (Join-Path $Backend "storage\private") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Backend "storage\backups") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Backend "storage\logs") | Out-Null

Write-Host "Inicializando SQLite..." -ForegroundColor Cyan
& $Py -m app.db_init

Write-Host "Ejecutando migraciones..." -ForegroundColor Cyan
& $Py -m app.migrate_db

Write-Host "" 
Write-Host "Setup listo." -ForegroundColor Green
Write-Host "Para iniciar backend:" -ForegroundColor Yellow
Write-Host "cd $Backend"
Write-Host ".\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port $BackendPort"
Write-Host ""
Write-Host "Para iniciar ngrok:" -ForegroundColor Yellow
Write-Host "ngrok http --url=$($NgrokUrl -replace '^https?://','') $BackendPort"
