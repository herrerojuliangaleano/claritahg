from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Client, Employee, Product, Unit
from ..schemas import ClientIn, EmployeeIn, ProductIn, UnitIn
from ..security import get_current_user, require_admin
from ..utils import next_code, audit, now_date

router = APIRouter(prefix="/catalogs", tags=["catalogs"])

MODEL_MAP = {
    "clients": (Client, ClientIn, "client_code", "CLI-", 6),
    "employees": (Employee, EmployeeIn, "employee_code", "EMP-", 3),
    "products": (Product, ProductIn, "product_code", "PROD-", 3),
    "units": (Unit, UnitIn, "unit_code", "UNI-", 3),
}

@router.get("/{kind}")
def list_kind(kind: str, q: str | None = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    if kind not in MODEL_MAP:
        raise HTTPException(404, detail="Catálogo inválido")
    model, _, _, _, _ = MODEL_MAP[kind]
    query = db.query(model)
    if q:
        if hasattr(model, "name"):
            query = query.filter(model.name.ilike(f"%{q}%"))
    return query.order_by(model.id.desc()).limit(500).all()

@router.post("/{kind}")
def create_kind(kind: str, payload: dict, db: Session = Depends(get_db), user=Depends(get_current_user)):
    if kind not in MODEL_MAP:
        raise HTTPException(404, detail="Catálogo inválido")
    model, schema, field, prefix, width = MODEL_MAP[kind]
    validated = schema(**payload)
    data = validated.model_dump()
    data[field] = next_code(db, model, field, prefix, width)
    if model is Client:
        data["registration_date"] = now_date()
    obj = model(**data)
    db.add(obj)
    audit(db, user, "CREAR", kind.upper(), data[field], "Alta desde panel")
    db.commit()
    db.refresh(obj)
    return obj

@router.patch("/{kind}/{obj_id}")
def update_kind(kind: str, obj_id: int, payload: dict, db: Session = Depends(get_db), user=Depends(get_current_user)):
    if kind not in MODEL_MAP:
        raise HTTPException(404, detail="Catálogo inválido")
    model, schema, field, prefix, width = MODEL_MAP[kind]
    obj = db.get(model, obj_id)
    if not obj:
        raise HTTPException(404, detail="Registro no encontrado")
    for k, v in payload.items():
        if hasattr(obj, k):
            setattr(obj, k, v)
    audit(db, user, "EDITAR", kind.upper(), getattr(obj, field, str(obj_id)), "Edición desde panel")
    db.commit()
    return obj

@router.delete("/{kind}/{obj_id}")
def deactivate_kind(kind: str, obj_id: int, db: Session = Depends(get_db), user=Depends(require_admin)):
    if kind not in MODEL_MAP:
        raise HTTPException(404, detail="Catálogo inválido")
    model, _, field, _, _ = MODEL_MAP[kind]
    obj = db.get(model, obj_id)
    if not obj:
        raise HTTPException(404, detail="Registro no encontrado")
    if hasattr(obj, "active"):
        obj.active = False
    audit(db, user, "DESACTIVAR", kind.upper(), getattr(obj, field, str(obj_id)), "Desactivación lógica")
    db.commit()
    return {"ok": True}
