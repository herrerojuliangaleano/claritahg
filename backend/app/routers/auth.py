from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User
from ..schemas import LoginRequest, TokenResponse, SetPasswordRequest
from ..security import verify_password, create_access_token, get_current_user, hash_password
from ..utils import audit

router = APIRouter(prefix="/auth", tags=["auth"])

def user_payload(user: User):
    return {
        "id": user.id,
        "user_code": user.user_code,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role.name if user.role else None,
        "unit_id": user.unit_id,
        "employee_id": user.employee_id,
        "permission_admin": user.permission_admin,
        "must_change_password": user.must_change_password,
    }

@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not user.active:
        raise HTTPException(401, detail="Usuario o contraseña inválidos")
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, detail="Usuario o contraseña inválidos")
    user.last_login_at = datetime.utcnow()
    audit(db, user, "LOGIN", "AUTH", user.user_code, "Ingreso al sistema")
    db.commit()
    token = create_access_token(str(user.id), {"must_change_password": user.must_change_password})
    return TokenResponse(access_token=token, must_change_password=user.must_change_password, user=user_payload(user))

@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_payload(user)

@router.post("/set-password")
def set_password(payload: SetPasswordRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    user.password_hash = hash_password(payload.new_password)
    user.must_change_password = False
    audit(db, user, "SET_PASSWORD", "AUTH", user.user_code, "Configuró contraseña")
    db.commit()
    return {"ok": True}
