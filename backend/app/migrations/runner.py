from __future__ import annotations

import importlib.util
from pathlib import Path
from sqlalchemy import Engine, text

VERSIONS_DIR = Path(__file__).resolve().parent / "versions"


def ensure_migration_table(conn) -> None:
    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            migration_id TEXT NOT NULL UNIQUE,
            description TEXT,
            applied_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """))


def applied_migrations(conn) -> set[str]:
    ensure_migration_table(conn)
    rows = conn.execute(text("SELECT migration_id FROM schema_migrations ORDER BY migration_id")).fetchall()
    return {row[0] for row in rows}


def load_migration(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"No pude cargar migración: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def iter_version_files() -> list[Path]:
    return sorted(p for p in VERSIONS_DIR.glob("*.py") if not p.name.startswith("__"))


def run_migrations(engine: Engine) -> list[str]:
    applied_now: list[str] = []
    with engine.begin() as conn:
        done = applied_migrations(conn)
        for path in iter_version_files():
            module = load_migration(path)
            migration_id = getattr(module, "MIGRATION_ID", path.stem)
            description = getattr(module, "DESCRIPTION", "")
            if migration_id in done:
                continue
            upgrade = getattr(module, "upgrade", None)
            if not callable(upgrade):
                raise RuntimeError(f"La migración {migration_id} no tiene función upgrade(conn)")
            upgrade(conn)
            conn.execute(
                text("INSERT INTO schema_migrations (migration_id, description) VALUES (:id, :description)"),
                {"id": migration_id, "description": description},
            )
            applied_now.append(migration_id)
    return applied_now
