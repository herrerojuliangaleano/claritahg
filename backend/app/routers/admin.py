from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User, Role, Permission, RolePermission, Employee, Unit
from ..schemas import UserCreate, UserUpdate
from ..security import require_admin
from ..utils import next_code, audit

router = APIRouter(prefix="/admin", tags=["admin"])

@router.get("/roles")
def roles(db: Session = Depends(get_db), user=Depends(require_admin)):
    return db.query(Role).all()

@router.get("/permissions")
def permissions(db: Session = Depends(get_db), user=Depends(require_admin)):
    return db.query(Permission).all()

@router.get("/users")
def list_users(db: Session = Depends(get_db), user=Depends(require_admin)):
    rows = []
    for u in db.query(User).order_by(User.id.desc()).all():
        rows.append({
            "id": u.id,
            "user_code": u.user_code,
            "username": u.username,
            "full_name": u.full_name,
            "role_id": u.role_id,
            "role": u.role.name if u.role else None,
            "unit_id": u.unit_id,
            "unit": u.unit.name if u.unit else None,
            "employee_id": u.employee_id,
            "employee": u.employee.name if u.employee else None,
            "active": u.active,
            "permission_admin": u.permission_admin,
            "must_change_password": u.must_change_password,
            "last_login_at": u.last_login_at,
        })
    return rows

@router.post("/users")
def create_user(payload: UserCreate, db: Session = Depends(get_db), admin=Depends(require_admin)):
    if db.query(User).filter_by(username=payload.username).first():
        raise HTTPException(400, detail="Ese username ya existe")
    role = db.get(Role, payload.role_id)
    if not role:
        raise HTTPException(400, detail="Rol inválido")
    data = payload.model_dump()
    new_user = User(
        user_code=next_code(db, User, "user_code", "USR-", 3),
        username=data["username"],
        full_name=data["full_name"],
        role_id=data["role_id"],
        unit_id=data.get("unit_id"),
        employee_id=data.get("employee_id"),
        active=data.get("active", True),
        permission_admin=data.get("permission_admin", False),
        password_hash=None,
        must_change_password=True,
    )
    db.add(new_user)
    audit(db, admin, "CREAR_USUARIO", "USUARIOS", new_user.username, "Usuario creado sin contraseña")
    db.commit()
    db.refresh(new_user)
    return {"ok": True, "user": {"id": new_user.id, "username": new_user.username, "must_change_password": True}}

@router.patch("/users/{user_id}")
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db), admin=Depends(require_admin)):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, detail="Usuario no encontrado")
    data = payload.model_dump(exclude_unset=True)
    reset = data.pop("reset_password", None)
    for k, v in data.items():
        setattr(u, k, v)
    if reset:
        u.password_hash = None
        u.must_change_password = True
    audit(db, admin, "EDITAR_USUARIO", "USUARIOS", u.username, "Usuario actualizado")
    db.commit()
    return {"ok": True}
