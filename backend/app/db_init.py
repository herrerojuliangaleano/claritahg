from datetime import date
from sqlalchemy.orm import Session
from .database import Base, engine, SessionLocal
from .models import *
from .migrations.runner import run_migrations
from .utils import now_date

PERMISSIONS = [
    ("dashboard.view", "Ver dashboard"),
    ("users.manage", "Administrar usuarios"),
    ("employees.manage", "Administrar empleados"),
    ("clients.manage", "Administrar clientes"),
    ("operation.manage", "Administrar días, vueltas y pedidos"),
    ("payments.manage", "Administrar pagos y deudas"),
    ("attendance.manage", "Administrar presentismo"),
    ("google.manage", "Administrar Google Sync"),
    ("backups.manage", "Administrar backups"),
]

DEFAULT_CONFIG = {
    "MONEDA": "ARS",
    "PAIS": "Argentina",
    "TIMEZONE": "America/Argentina/Buenos_Aires",
    "FORMATO_FECHA": "dd/mm/yyyy",
    "FORMATO_HORA": "HH:mm",
    "PRECIO_BIDON_20L_DEFAULT": "0",
    "PERMITIR_CERRAR_VUELTA_CON_DIFERENCIA": "NO",
    "PAGO_PROPORCIONAL_SALIDA_TEMPRANA": "SI",
    "FUENTE_PRINCIPAL": "SQLite local",
    "AUTH_GOOGLE": "OAuth",
}

def seed(db: Session):
    admin_role = db.query(Role).filter_by(name="ADMIN").first() or Role(name="ADMIN", description="Administrador total")
    receiver_role = db.query(Role).filter_by(name="RECEPTOR").first() or Role(name="RECEPTOR", description="Carga pedidos y operación")
    delivery_role = db.query(Role).filter_by(name="REPARTO").first() or Role(name="REPARTO", description="Opera la Moto/Ruta")
    db.add_all([admin_role, receiver_role, delivery_role])
    db.flush()

    for code, desc in PERMISSIONS:
        if not db.query(Permission).filter_by(code=code).first():
            db.add(Permission(code=code, description=desc))
    db.flush()

    for perm in db.query(Permission).all():
        if not db.query(RolePermission).filter_by(role_id=admin_role.id, permission_id=perm.id).first():
            db.add(RolePermission(role_id=admin_role.id, permission_id=perm.id))

    unit = db.query(Unit).filter_by(unit_code="UNI-001").first()
    if not unit:
        unit = Unit(unit_code="UNI-001", name="Moto 1", type="MOTO", active=True, notes="Unidad principal")
        db.add(unit)

    product = db.query(Product).filter_by(product_code="PROD-001").first()
    if not product:
        product = Product(product_code="PROD-001", name="Bidón 20L", category="BIDON", capacity_liters=20, base_price=0, active=True)
        db.add(product)

    admin = db.query(User).filter_by(username="admin").first()
    if not admin:
        admin = User(
            user_code="USR-001",
            username="admin",
            full_name="Administrador",
            role_id=admin_role.id,
            password_hash=None,
            must_change_password=True,
            active=True,
            permission_admin=True,
        )
        db.add(admin)

    for key, value in DEFAULT_CONFIG.items():
        if not db.query(AppConfig).filter_by(key=key).first():
            db.add(AppConfig(key=key, value=value, description="Configuración inicial"))

    for module in ["CLIENTES", "OPERACION", "EMPLEADOS", "REPORTES", "CONFIG_AUDITORIA"]:
        if not db.query(GoogleSheetMapping).filter_by(module=module).first():
            db.add(GoogleSheetMapping(module=module, active=True))

    db.commit()


def init_db():
    Base.metadata.create_all(bind=engine)
    run_migrations(engine)
    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()

if __name__ == "__main__":
    init_db()
    print("Base SQLite inicializada correctamente.")
