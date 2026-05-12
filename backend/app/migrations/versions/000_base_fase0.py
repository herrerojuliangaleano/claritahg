MIGRATION_ID = "000_base_fase0"
DESCRIPTION = "Marca la base saneada Fase 0 como punto de partida para futuros parches."


def upgrade(conn):
    # No-op: la estructura inicial se crea con SQLAlchemy create_all().
    # Las próximas fases agregarán migraciones reales versionadas.
    return None
