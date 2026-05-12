from .database import engine, Base
from .models import *  # noqa: F401,F403 - importa modelos para registrar metadata
from .migrations.runner import run_migrations


def main():
    Base.metadata.create_all(bind=engine)
    applied = run_migrations(engine)
    if applied:
        print("Migraciones aplicadas:")
        for item in applied:
            print(f"- {item}")
    else:
        print("No había migraciones pendientes.")


if __name__ == "__main__":
    main()
