@echo off
title ClaritaHG Sodera - Inicio completo

set "APP_DIR=C:\Sistemas\claritahg-sodera"
set "BACKEND_PORT=8010"
set "NGROK_DOMAIN=claritahg.ngrok.app"
set "FRONTEND_URL=https://claritahg-frontend.onrender.com"

echo Iniciando ClaritaHG Sodera...
echo.

if not exist "%APP_DIR%\backend\.venv\Scripts\python.exe" (
    echo No encontre el venv en: %APP_DIR%\backend\.venv
    echo Primero ejecuta:
    echo powershell -ExecutionPolicy Bypass -File "%APP_DIR%\setup_local_claritahg.ps1"
    echo.
    pause
    exit /b 1
)

start "ClaritaHG Backend" cmd /k "cd /d %APP_DIR%\backend && .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port %BACKEND_PORT%"

timeout /t 5 /nobreak >nul

start "ClaritaHG Ngrok" cmd /k "ngrok http --url=%NGROK_DOMAIN% %BACKEND_PORT%"

echo.
echo Sistema iniciado.
echo Backend: http://127.0.0.1:%BACKEND_PORT%
echo Ngrok: https://%NGROK_DOMAIN%
echo API: https://%NGROK_DOMAIN%/api
echo Frontend: %FRONTEND_URL%
echo.
echo Si cambiaste carpeta, dominio o frontend, edita este .bat.
echo.
pause
