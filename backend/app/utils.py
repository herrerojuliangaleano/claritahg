from datetime import datetime, date
from sqlalchemy.orm import Session
from sqlalchemy import func
from .models import AuditLog

ARG_DATE = "%d/%m/%Y"

def now_date() -> date:
    return datetime.now().date()

def now_time() -> str:
    return datetime.now().strftime("%H:%M")

def yyyymmdd(d: date | None = None) -> str:
    d = d or now_date()
    return d.strftime("%Y%m%d")

def next_code(db: Session, model, field_name: str, prefix: str, width: int = 4) -> str:
    count = db.query(func.count(model.id)).scalar() or 0
    return f"{prefix}{count + 1:0{width}d}"

def dated_code(db: Session, model, field_name: str, prefix: str, d: date | None = None, width: int = 4) -> str:
    d = d or now_date()
    base = f"{prefix}-{d.strftime('%Y%m%d')}-"
    col = getattr(model, field_name)
    count = db.query(func.count(model.id)).filter(col.like(f"{base}%")).scalar() or 0
    return f"{base}{count + 1:0{width}d}"

def format_date_ar(value):
    if not value:
        return ""
    if isinstance(value, str):
        return value
    return value.strftime("%d/%m/%Y")

def format_money_ar(value):
    try:
        n = float(value or 0)
    except Exception:
        n = 0
    s = f"{n:,.2f}"
    return "$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")

def parse_hhmm_to_hours(start: str | None, end: str | None) -> float:
    if not start or not end:
        return 0
    try:
        sh, sm = [int(x) for x in start.split(":")]
        eh, em = [int(x) for x in end.split(":")]
        return round(((eh * 60 + em) - (sh * 60 + sm)) / 60, 2)
    except Exception:
        return 0

def audit(db: Session, user, action: str, module: str, record_id: str | None = None, detail: str | None = None):
    code = dated_code(db, AuditLog, "log_code", "LOG")
    entry = AuditLog(
        log_code=code,
        log_date=now_date(),
        log_time=now_time(),
        user_id=getattr(user, "id", None),
        username=getattr(user, "username", None),
        action=action,
        module=module,
        record_id=record_id,
        detail=detail,
    )
    db.add(entry)
