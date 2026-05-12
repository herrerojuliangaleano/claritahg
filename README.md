# ClaritaHG Sodera - Base Fase 0 Deploy Ready

Base limpia para trabajar por parches.

Arquitectura:

```text
Frontend Render → ngrok → backend local → SQLite local
```

Backend local:

```text
127.0.0.1:8010
```

Ngrok fijo:

```text
https://claritahg.ngrok.app
```

API pública:

```text
https://claritahg.ngrok.app/api
```

## Setup local inicial

```powershell
cd C:\Sistemas\claritahg-sodera
powershell -ExecutionPolicy Bypass -File .\setup_local_claritahg.ps1 -FrontendUrl "https://claritahg-frontend.onrender.com" -NgrokUrl "https://claritahg.ngrok.app" -BackendPort 8010
```

## Iniciar sistema

```text
iniciar_claritahg_sodera.bat
```

## Actualizar venv después de cada parche

Si un parche cambia `backend/requirements.txt` o agrega migraciones:

```powershell
cd C:\Sistemas\claritahg-sodera
powershell -ExecutionPolicy Bypass -File .\actualizar_venv.ps1
```

## Render

```text
Root Directory: vacío
Build Command: cd frontend && npm install && npm run build
Publish Directory: frontend/dist
```

Variable:

```env
VITE_API_URL=https://claritahg.ngrok.app/api
```

## Google OAuth

Redirect URI:

```text
https://claritahg.ngrok.app/api/google/oauth/callback
```

## No subir a Git

```text
backend/.venv/
backend/.env
backend/storage/
frontend/node_modules/
frontend/dist/
credentials.json
token.json
```
# claritahg
