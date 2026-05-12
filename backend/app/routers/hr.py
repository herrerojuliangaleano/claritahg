from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Employee, Attendance, Advance, EmployeeDiscount
from ..schemas import AttendanceIn, AdvanceIn, DiscountIn
from ..security import get_current_user
from ..utils import now_date, now_time, dated_code, parse_hhmm_to_hours, audit

router = APIRouter(prefix="/hr", tags=["hr"])

@router.get("/attendance")
def list_attendance(work_date: str | None = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    q = db.query(Attendance)
    if work_date:
        from datetime import datetime
        q = q.filter(Attendance.work_date == datetime.strptime(work_date, "%Y-%m-%d").date())
    return q.order_by(Attendance.id.desc()).limit(300).all()

@router.post("/attendance")
def mark_attendance(payload: AttendanceIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    emp = db.get(Employee, payload.employee_id)
    if not emp: raise HTTPException(400, detail="Empleado inválido")
    if payload.status == "AUSENTE" and not payload.absence_reason:
        raise HTTPException(400, detail="Si falta, cargá la razón")
    if payload.status == "SALIO_TEMPRANO" and not payload.early_leave_reason:
        raise HTTPException(400, detail="Si sale temprano, cargá la razón")
    existing = db.query(Attendance).filter_by(work_date=payload.work_date, employee_id=emp.id).first()
    hours = parse_hhmm_to_hours(payload.start_time, payload.end_time)
    theoretical = emp.daily_wage or (hours * (emp.hourly_wage or 0))
    calculated = (hours * emp.hourly_wage) if emp.payment_type == "POR_HORA" else theoretical
    if emp.payment_type == "POR_DIA" and payload.status in ["SALIO_TEMPRANO", "MEDIO_DIA"] and emp.default_start_time and emp.default_end_time:
        full_hours = parse_hhmm_to_hours(emp.default_start_time, emp.default_end_time) or 1
        calculated = round((emp.daily_wage or 0) * min(hours / full_hours, 1), 2)
    data = payload.model_dump()
    if existing:
        a = existing
        for k, v in data.items(): setattr(a, k, v)
    else:
        a = Attendance(attendance_code=f"ASI-{payload.work_date.strftime('%Y%m%d')}-{emp.employee_code}", **data)
        db.add(a)
    a.hours_worked = hours
    a.theoretical_day_pay = theoretical
    a.calculated_pay = calculated
    a.created_by = user.full_name
    audit(db, user, "MARCAR_ASISTENCIA", "ASISTENCIA", a.attendance_code, payload.status)
    db.commit(); db.refresh(a)
    return a

@router.get("/advances")
def list_advances(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(Advance).order_by(Advance.id.desc()).limit(300).all()

@router.post("/advances")
def create_advance(payload: AdvanceIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    emp = db.get(Employee, payload.employee_id)
    if not emp: raise HTTPException(400, detail="Empleado inválido")
    a = Advance(advance_code=dated_code(db, Advance, "advance_code", "ADE"), advance_date=now_date(), advance_time=now_time(), employee_id=emp.id, amount=payload.amount, method=payload.method, discount_period=payload.discount_period, status="PENDIENTE", created_by=user.full_name, notes=payload.notes)
    db.add(a); audit(db, user, "CARGAR_ADELANTO", "ADELANTOS", a.advance_code)
    db.commit(); db.refresh(a)
    return a

@router.get("/discounts")
def list_discounts(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(EmployeeDiscount).order_by(EmployeeDiscount.id.desc()).limit(300).all()

@router.post("/discounts")
def create_discount(payload: DiscountIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    emp = db.get(Employee, payload.employee_id)
    if not emp: raise HTTPException(400, detail="Empleado inválido")
    d = EmployeeDiscount(discount_code=dated_code(db, EmployeeDiscount, "discount_code", "DES"), discount_date=now_date(), discount_time=now_time(), employee_id=emp.id, discount_type=payload.discount_type, concept=payload.concept, amount=payload.amount, discount_period=payload.discount_period, status="PENDIENTE", created_by=user.full_name, notes=payload.notes)
    db.add(d); audit(db, user, "CARGAR_DESCUENTO", "DESCUENTOS", d.discount_code)
    db.commit(); db.refresh(d)
    return d
