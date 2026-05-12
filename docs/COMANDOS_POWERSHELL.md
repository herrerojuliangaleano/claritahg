# Comandos PowerShell - ClaritaHG Base Fase 0

> Usar estos comandos desde la raíz del proyecto.
> Esta base no incluye `.bat`: el entorno se genera por PC con PowerShell.

## 1) Verificar Python 3.11

```powershell
py -0p
```

Debe aparecer una instalación `3.11`. Si no está:

```powershell
winget install Python.Python.3.11
```

Cerrá y abrí PowerShell de nuevo.

## 2) Crear backend local con venv

```powershell
cd backend
if (Test-Path .venv) { Remove-Item -Recurse -Force .venv }
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m app.db_init
cd ..
```

## 3) Levantar backend

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Probar:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

## 4) Instalar frontend local, si querés probarlo sin Render

En otra PowerShell:

```powershell
cd frontend
npm install
if (!(Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```

## 5) Build frontend para Render

```powershell
cd frontend
npm install
npm run build
```

## 6) Correr migraciones SQLite

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.migrate_db
cd ..
```

## 7) Limpiar archivos locales antes de comprimir o subir

```powershell
Remove-Item -Recurse -Force backend\.venv -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force backend\storage -ErrorAction SilentlyContinue
Remove-Item -Force backend\.env -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force frontend\node_modules -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force frontend\dist -ErrorAction SilentlyContinue
Get-ChildItem -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
```

## 8) Backend con ngrok específico

Primero, dejá corriendo el backend en `127.0.0.1:8000`.

Luego, en otra PowerShell:

```powershell
ngrok config add-authtoken TU_AUTHTOKEN
ngrok http --url=TU_DOMINIO_NGROK 8000
```

Ejemplo con dominio reservado/dev domain:

```powershell
ngrok http --url=claritahg.ngrok-free.app 8000
```

En `backend/.env`, configurar:

```env
PUBLIC_BACKEND_URL=https://claritahg.ngrok-free.app
CORS_ALLOW_ALL=true
```

Después reiniciar backend.

El frontend Render debe apuntar a:

```env
VITE_API_URL=https://claritahg.ngrok-free.app/api
```

Para Google OAuth, el redirect URI debe ser:

```text
https://claritahg.ngrok-free.app/api/google/oauth/callback
```
