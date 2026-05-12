# Fase 0 - Base limpia para parches

Esta fase no cambia la lógica de negocio. Deja la app preparada para crecer sin romper la instalación local.

## Decisiones cerradas

- SQLite local es la fuente principal.
- Google Sheets es espejo/reporte, no fuente principal.
- OAuth se usa desde el backend local.
- El frontend puede estar en Render.
- El backend corre en la laptop/PC y se expone con ngrok.
- Cada PC genera su propio `.venv`.
- No se copian tokens, credenciales ni bases locales dentro del ZIP.

## Contenido saneado

Se excluye:

```text
.git/
backend/.venv/
backend/.env
backend/storage/
__pycache__/
frontend/node_modules/
frontend/dist/
```

## Punto de partida técnico

- Backend: FastAPI + SQLAlchemy + SQLite.
- Frontend: React + Vite.
- Auth: usuario creado sin contraseña y primer ingreso obligatorio.
- Sync: Google OAuth + Sheets.
- Migraciones: `backend/app/migrations/`.

## Cómo crear un parche futuro

1. Hacer cambios de modelo/backend/frontend.
2. Si se agregan columnas o tablas, agregar migración en `backend/app/migrations/versions/`.
3. Probar sobre una base existente.
4. Probar sobre una base nueva.
5. Empaquetar patch.
