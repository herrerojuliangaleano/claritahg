from fastapi import HTTPException
from sqlalchemy.orm import Session
from .models import *
from .utils import next_code, dated_code, now_date, now_time

CODE_MAP = {
    Client: ("client_code", "CLI-", 6),
    Employee: ("employee_code", "EMP-", 3),
    Unit: ("unit_code", "UNI-", 3),
    Product: ("product_code", "PROD-", 3),
}

def obj_to_dict(obj):
    data = {}
    for col in obj.__table__.columns:
        value = getattr(obj, col.name)
        data[col.name] = value
    return data

def get_or_404(db: Session, model, obj_id: int):
    obj = db.get(model, obj_id)
    if not obj:
        raise HTTPException(404, detail="Registro no encontrado")
    return obj

def apply_update(obj, payload):
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(obj, k, v)
    return obj

def create_simple(db: Session, model, payload, user=None):
    data = payload.model_dump()
    if model in CODE_MAP:
        field, prefix, width = CODE_MAP[model]
        data[field] = next_code(db, model, field, prefix, width)
    obj = model(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj
