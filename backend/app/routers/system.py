import shutil
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..config import STORAGE_DIR, BACKUPS_DIR, settings
from ..models import AuditLog, AppConfig
from ..security import require_admin, get_current_user
from ..utils import audit

router = APIRouter(prefix="/system", tags=["system"])

@router.get("/health")
def health():
    return {"ok": True, "app": settings.app_name}

@router.get("/config")
def config(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(AppConfig).order_by(AppConfig.key).all()

@router.patch("/config/{key}")
def set_config(key: str, value: str, db: Session = Depends(get_db), user=Depends(require_admin)):
    item = db.query(AppConfig).filter_by(key=key).first()
    if not item:
        item = AppConfig(key=key, value=value)
        db.add(item)
    else:
        item.value = value
    audit(db, user, "EDITAR_CONFIG", "CONFIG", key, value)
    db.commit()
    return item

@router.get("/audit")
def audit_logs(db: Session = Depends(get_db), user=Depends(require_admin)):
    return db.query(AuditLog).order_by(AuditLog.id.desc()).limit(500).all()

@router.get("/backups")
def list_backups(user=Depends(require_admin)):
    files = sorted(BACKUPS_DIR.glob("*.sqlite3"), reverse=True)
    return [{"name": f.name, "size": f.stat().st_size, "created": datetime.fromtimestamp(f.stat().st_mtime)} for f in files]

@router.post("/backups/create")
def create_backup(db: Session = Depends(get_db), user=Depends(require_admin)):
    db_path = STORAGE_DIR / "sodera.sqlite3"
    if not db_path.exists():
        raise HTTPException(404, detail="No encontré la base SQLite")
    name = f"backup-sodera-{datetime.now().strftime('%Y%m%d-%H%M%S')}.sqlite3"
    dest = BACKUPS_DIR / name
    shutil.copy2(db_path, dest)
    audit(db, user, "CREAR_BACKUP", "BACKUPS", name)
    db.commit()
    return {"ok": True, "name": name}
