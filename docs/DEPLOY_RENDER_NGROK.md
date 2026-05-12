# Deploy ClaritaHG: Render + backend local por ngrok

Arquitectura:

```text
Frontend en Render
↓
https://claritahg.ngrok.app/api
↓
Backend local en 127.0.0.1:8010
↓
SQLite local
```

## 1. Carpeta local

Dejá la app en:

```text
C:\Sistemas\claritahg-sodera
```

Si usás otra ruta, editá `iniciar_claritahg_sodera.bat`.

## 2. Setup local inicial

Abrí PowerShell:

```powershell
cd C:\Sistemas\claritahg-sodera
powershell -ExecutionPolicy Bypass -File .\setup_local_claritahg.ps1 -FrontendUrl "https://claritahg-frontend.onrender.com" -NgrokUrl "https://claritahg.ngrok.app" -BackendPort 8010
```

Esto crea `.venv`, instala `backend/requirements.txt`, crea `.env`, inicializa SQLite y corre migraciones.

## 3. Iniciar backend + ngrok

Después del setup podés usar:

```text
iniciar_claritahg_sodera.bat
```

O manual:

```powershell
cd C:\Sistemas\claritahg-sodera\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

En otra PowerShell:

```powershell
ngrok http --url=claritahg.ngrok.app 8010
```

Probar:

```text
http://127.0.0.1:8010/health
https://claritahg.ngrok.app/health
```

## 4. Render frontend

En Render, crear Static Site conectado al repo.

Si el repo tiene `frontend/` en la raíz:

```text
Root Directory: vacío
Build Command: cd frontend && npm install && npm run build
Publish Directory: frontend/dist
```

Variable de entorno:

```env
VITE_API_URL=https://claritahg.ngrok.app/api
```

Después usar:

```text
Manual Deploy > Clear build cache & deploy
```

## 5. Google OAuth

En Google Cloud, agregar redirect URI:

```text
https://claritahg.ngrok.app/api/google/oauth/callback
```

En `backend/.env` debe quedar:

```env
PUBLIC_BACKEND_URL=https://claritahg.ngrok.app
```

Sin `/api`.

## 6. Flujo por cada parche nuevo

Cada vez que te pase un parche:

1. Cerrá backend y ngrok.
2. Copiá el parche encima de la carpeta local.
3. Si el parche trae `backend/requirements.txt` nuevo, corré:

```powershell
cd C:\Sistemas\claritahg-sodera
powershell -ExecutionPolicy Bypass -File .\actualizar_venv.ps1
```

4. Si el parche trae migraciones, el mismo script las ejecuta.
5. Probá backend local:

```text
http://127.0.0.1:8010/health
```

6. Iniciá ngrok y probá:

```text
https://claritahg.ngrok.app/health
```

7. Subí cambios a GitHub y redeploy en Render.

## 7. No subir a Git

```text
backend/.venv/
backend/.env
backend/storage/
frontend/node_modules/
frontend/dist/
credentials.json
token.json
```
