from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from .config import settings
from .database import get_db
from .models import User, Role

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return password == ""
    return pwd_context.verify(password, password_hash)

def create_access_token(subject: str, extra: dict | None = None) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.token_expire_minutes)
    data = {"sub": subject, "exp": expire}
    if extra:
        data.update(extra)
    return jwt.encode(data, settings.jwt_secret, algorithm="HS256")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No autenticado",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        user_id = int(payload.get("sub"))
    except (JWTError, TypeError, ValueError):
        raise credentials_exc
    user = db.get(User, user_id)
    if not user or not user.active:
        raise credentials_exc
    return user

def require_admin(user: User = Depends(get_current_user)) -> User:
    role_name = user.role.name if user.role else ""
    if role_name != "ADMIN" and not user.permission_admin:
        raise HTTPException(status_code=403, detail="Requiere permiso admin")
    return user
