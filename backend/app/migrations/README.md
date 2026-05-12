# Migraciones SQLite

Esta carpeta es el punto de control para los parches futuros.

Regla:
- `Base.metadata.create_all()` crea tablas nuevas.
- Las migraciones de `versions/` agregan columnas, índices o tablas necesarias sobre bases existentes.
- Cada migración se registra en `schema_migrations` para no correr dos veces.

Para un parche nuevo:
1. Crear archivo `backend/app/migrations/versions/001_nombre_del_parche.py`.
2. Definir `MIGRATION_ID`, `DESCRIPTION` y `upgrade(conn)`.
3. Usar helpers como `add_column_if_missing()` para que el parche sea seguro.
4. Ejecutar `python -m app.migrate_db` o levantar el backend.
