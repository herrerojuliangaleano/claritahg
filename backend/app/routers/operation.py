from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..database import get_db
from ..models import *
from ..schemas import DayOpenRequest, DayCloseRequest, RoundCreate, RoundClose, OrderCreate, OrderUpdate, DeliverOrderRequest, PaymentCreate
from ..security import get_current_user
from ..utils import now_date, now_time, yyyymmdd, dated_code, audit

router = APIRouter(prefix="/operation", tags=["operation"])

@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), user=Depends(get_current_user)):
    today = now_date()
    day = db.query(OperationalDay).filter_by(work_date=today).first()
    return {
        "today": today,
        "day": day,
        "clients": db.query(func.count(Client.id)).scalar() or 0,
        "active_clients": db.query(func.count(Client.id)).filter(Client.active == True).scalar() or 0,
        "pending_orders": db.query(func.count(Order.id)).filter(Order.delivery_date == today, Order.status.in_(["PENDIENTE", "ASIGNADO", "EN_REPARTO"])).scalar() or 0,
        "delivered_orders": db.query(func.count(Order.id)).filter(Order.delivery_date == today, Order.status == "ENTREGADO").scalar() or 0,
        "debt_total": round(db.query(func.coalesce(func.sum(Client.current_debt), 0)).scalar() or 0, 2),
        "open_rounds": db.query(func.count(DeliveryRound.id)).filter(DeliveryRound.status.in_(["ABIERTA", "EN_REPARTO"])).scalar() or 0,
    }

@router.get("/days")
def list_days(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(OperationalDay).order_by(OperationalDay.work_date.desc()).limit(200).all()

@router.post("/days/open")
def open_day(payload: DayOpenRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    if db.query(OperationalDay).filter_by(work_date=payload.work_date).first():
        raise HTTPException(400, detail="Ese día ya existe")
    day = OperationalDay(
        day_code=f"DIA-{payload.work_date.strftime('%Y%m%d')}",
        work_date=payload.work_date,
        status="ABIERTO" if payload.had_delivery else "NO_ABRIO",
        opening_time=payload.opening_time or now_time(),
        opened_by=user.full_name,
        had_delivery=payload.had_delivery,
        closing_notes=payload.notes,
    )
    db.add(day)
    audit(db, user, "ABRIR_DIA", "DIAS_OPERATIVOS", day.day_code)
    db.commit(); db.refresh(day)
    return day

@router.patch("/days/{day_id}/close")
def close_day(day_id: int, payload: DayCloseRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    day = db.get(OperationalDay, day_id)
    if not day: raise HTTPException(404, detail="Día no encontrado")
    if payload.status in ["CERRADO_ANTES", "NO_ABRIO"] and not payload.closing_reason:
        raise HTTPException(400, detail="Debe indicar motivo")
    day.status = payload.status
    day.closing_time = payload.closing_time or now_time()
    day.closed_by = user.full_name
    day.closing_reason = payload.closing_reason
    day.closing_notes = payload.closing_notes
    recompute_day(db, day)
    audit(db, user, "CERRAR_DIA", "DIAS_OPERATIVOS", day.day_code, payload.closing_reason)
    db.commit(); db.refresh(day)
    return day

@router.get("/rounds")
def list_rounds(day_id: int | None = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    q = db.query(DeliveryRound)
    if day_id: q = q.filter_by(day_id=day_id)
    return q.order_by(DeliveryRound.id.desc()).limit(200).all()

@router.post("/rounds")
def create_round(payload: RoundCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    day = db.get(OperationalDay, payload.day_id)
    unit = db.get(Unit, payload.unit_id)
    if not day or not unit: raise HTTPException(400, detail="Día o unidad inválidos")
    opened = db.query(DeliveryRound).filter(DeliveryRound.unit_id == unit.id, DeliveryRound.status.in_(["ABIERTA", "EN_REPARTO"])).first()
    if opened:
        raise HTTPException(400, detail="Ya hay una vuelta abierta para esta unidad")
    num = (db.query(func.max(DeliveryRound.round_number)).filter_by(day_id=day.id, unit_id=unit.id).scalar() or 0) + 1
    r = DeliveryRound(
        round_code=f"VTA-{day.work_date.strftime('%Y%m%d')}-{unit.unit_code.replace('-', '')}-{num:02d}",
        day_id=day.id,
        unit_id=unit.id,
        round_number=num,
        status="ABIERTA",
        start_time=payload.start_time or now_time(),
        bottles_loaded=payload.bottles_loaded,
        opened_by=user.full_name,
        notes=payload.notes,
    )
    db.add(r); db.flush()
    db.add(BottleMovement(movement_code=dated_code(db, BottleMovement, "movement_code", "MOVB"), movement_date=day.work_date, movement_time=r.start_time, day_id=day.id, round_id=r.id, unit_id=unit.id, movement_type="CARGA_A_REPARTO", bottle_status="OK", quantity=payload.bottles_loaded, created_by=user.full_name))
    day.status = "EN_REPARTO"
    audit(db, user, "ABRIR_VUELTA", "VUELTAS_REPARTO", r.round_code)
    db.commit(); db.refresh(r)
    return r

@router.patch("/rounds/{round_id}/close")
def close_round(round_id: int, payload: RoundClose, db: Session = Depends(get_db), user=Depends(get_current_user)):
    r = db.get(DeliveryRound, round_id)
    if not r: raise HTTPException(404, detail="Vuelta no encontrada")
    sold = db.query(func.coalesce(func.sum(Order.quantity), 0)).filter(Order.round_id == r.id, Order.status == "ENTREGADO").scalar() or 0
    payments = db.query(Payment).filter_by(round_id=r.id).all()
    r.bottles_sold = int(sold)
    r.bottles_returned = payload.bottles_returned
    r.bottles_broken = payload.bottles_broken
    r.bottles_to_review = payload.bottles_to_review
    r.difference = r.bottles_loaded - r.bottles_sold - r.bottles_returned - r.bottles_broken - r.bottles_to_review
    if r.difference != 0 and not payload.force_close_with_difference:
        raise HTTPException(400, detail=f"La vuelta no cierra. Diferencia: {r.difference}")
    r.status = "CON_DIFERENCIA" if r.difference != 0 else "CERRADA"
    r.end_time = payload.end_time or now_time()
    r.closed_by = user.full_name
    r.notes = payload.notes
    r.total_cash = sum(p.cash_amount for p in payments)
    r.total_transfer = sum(p.transfer_amount for p in payments)
    r.total_debt_generated = sum(p.debt_generated for p in payments)
    day = db.get(OperationalDay, r.day_id)
    if payload.bottles_returned:
        db.add(BottleMovement(movement_code=dated_code(db, BottleMovement, "movement_code", "MOVB"), movement_date=day.work_date, movement_time=r.end_time, day_id=day.id, round_id=r.id, unit_id=r.unit_id, movement_type="DEVOLUCION_A_DEPOSITO", bottle_status="OK", quantity=payload.bottles_returned, created_by=user.full_name))
    if payload.bottles_broken:
        db.add(BottleMovement(movement_code=dated_code(db, BottleMovement, "movement_code", "MOVB"), movement_date=day.work_date, movement_time=r.end_time, day_id=day.id, round_id=r.id, unit_id=r.unit_id, movement_type="BAJA_ROTO", bottle_status="ROTO", quantity=payload.bottles_broken, reason="Cierre de vuelta", created_by=user.full_name))
    if payload.bottles_to_review:
        db.add(BottleMovement(movement_code=dated_code(db, BottleMovement, "movement_code", "MOVB"), movement_date=day.work_date, movement_time=r.end_time, day_id=day.id, round_id=r.id, unit_id=r.unit_id, movement_type="A_REVISAR", bottle_status="A_REVISAR", quantity=payload.bottles_to_review, reason="Cierre de vuelta", created_by=user.full_name))
    recompute_day(db, day)
    audit(db, user, "CERRAR_VUELTA", "VUELTAS_REPARTO", r.round_code, f"Diferencia {r.difference}")
    db.commit(); db.refresh(r)
    return r

@router.get("/orders")
def list_orders(delivery_date: str | None = None, status: str | None = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    q = db.query(Order)
    if delivery_date:
        q = q.filter(Order.delivery_date == datetime.strptime(delivery_date, "%Y-%m-%d").date())
    if status:
        q = q.filter(Order.status == status)
    rows=[]
    for o in q.order_by(Order.id.desc()).limit(500).all():
        rows.append(order_payload(o))
    return rows

@router.post("/orders")
def create_order(payload: OrderCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    c = db.get(Client, payload.client_id); p = db.get(Product, payload.product_id)
    if not c or not p: raise HTTPException(400, detail="Cliente o producto inválido")
    unit_price = payload.unit_price if payload.unit_price is not None else (c.special_price or p.base_price or 0)
    total_order = unit_price * payload.quantity
    previous_debt = c.current_debt or 0
    order = Order(
        order_code=dated_code(db, Order, "order_code", "PED", payload.delivery_date),
        created_date=now_date(), created_time=now_time(), delivery_date=payload.delivery_date,
        day_id=payload.day_id, round_id=payload.round_id, client_id=c.id, product_id=p.id,
        quantity=payload.quantity, unit_price=unit_price, total_order=total_order,
        previous_debt=previous_debt, total_to_collect=total_order + previous_debt,
        unit_id=payload.unit_id, status="PENDIENTE", origin=payload.origin,
        requires_review=payload.requires_review or payload.origin == "REPARTO",
        created_by=user.full_name, notes=payload.notes,
    )
    db.add(order)
    audit(db, user, "CREAR_PEDIDO", "PEDIDOS", order.order_code)
    db.commit(); db.refresh(order)
    return order_payload(order)

@router.patch("/orders/{order_id}")
def update_order(order_id: int, payload: OrderUpdate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    o = db.get(Order, order_id)
    if not o: raise HTTPException(404, detail="Pedido no encontrado")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items(): setattr(o, k, v)
    if payload.quantity is not None or payload.unit_price is not None:
        o.total_order = o.quantity * o.unit_price
        o.total_to_collect = o.total_order + o.previous_debt
    audit(db, user, "EDITAR_PEDIDO", "PEDIDOS", o.order_code)
    db.commit(); db.refresh(o)
    return order_payload(o)

@router.post("/orders/{order_id}/deliver")
def deliver_order(order_id: int, payload: DeliverOrderRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    o = db.get(Order, order_id)
    if not o: raise HTTPException(404, detail="Pedido no encontrado")
    if payload.round_id:
        r = db.get(DeliveryRound, payload.round_id)
        if not r: raise HTTPException(400, detail="Vuelta inválida")
        o.round_id = r.id; o.day_id = r.day_id; o.unit_id = r.unit_id
    total_to_collect = o.total_order + o.previous_debt
    paid = payload.cash_amount + payload.transfer_amount + payload.other_amount + payload.debt_collected
    debt_generated = max(0, total_to_collect - paid)
    payment = Payment(
        payment_code=dated_code(db, Payment, "payment_code", "COB"), payment_date=now_date(), payment_time=now_time(),
        order_id=o.id, client_id=o.client_id, day_id=o.day_id, round_id=o.round_id, unit_id=o.unit_id,
        total_order=o.total_order, previous_debt=o.previous_debt, total_to_collect=total_to_collect,
        cash_amount=payload.cash_amount, transfer_amount=payload.transfer_amount, other_amount=payload.other_amount,
        debt_generated=debt_generated, debt_collected=payload.debt_collected,
        main_method=main_method(payload.cash_amount, payload.transfer_amount, payload.other_amount),
        created_by=user.full_name, notes=payload.notes,
    )
    db.add(payment); db.flush()
    c = db.get(Client, o.client_id)
    new_debt = max(0, (c.current_debt or 0) - payload.debt_collected) + debt_generated
    if debt_generated > 0:
        db.add(AccountMovement(movement_code=dated_code(db, AccountMovement, "movement_code", "CTA"), movement_date=now_date(), movement_time=now_time(), client_id=c.id, movement_type="DEUDA_GENERADA", order_id=o.id, payment_id=payment.id, debit=debt_generated, credit=0, resulting_balance=new_debt, created_by=user.full_name, notes="Deuda generada por entrega"))
    if payload.debt_collected > 0:
        balance_after_credit = max(0, (c.current_debt or 0) - payload.debt_collected)
        db.add(AccountMovement(movement_code=dated_code(db, AccountMovement, "movement_code", "CTA"), movement_date=now_date(), movement_time=now_time(), client_id=c.id, movement_type="PAGO_DEUDA", order_id=o.id, payment_id=payment.id, debit=0, credit=payload.debt_collected, resulting_balance=balance_after_credit, created_by=user.full_name, notes="Cobro de deuda anterior"))
    c.current_debt = new_debt
    c.last_purchase_date = now_date()
    o.status = "ENTREGADO"
    o.confirmed_by = user.full_name
    if o.round_id:
        round_obj = db.get(DeliveryRound, o.round_id)
        round_obj.bottles_sold = (db.query(func.coalesce(func.sum(Order.quantity), 0)).filter(Order.round_id == o.round_id, Order.status == "ENTREGADO").scalar() or 0)
    if o.day_id:
        recompute_day(db, db.get(OperationalDay, o.day_id))
    audit(db, user, "ENTREGAR_PEDIDO", "PEDIDOS", o.order_code, f"Cobro {payment.payment_code}")
    db.commit(); db.refresh(o)
    return {"order": order_payload(o), "payment": payment}

@router.post("/payments")
def create_payment(payload: PaymentCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    c = db.get(Client, payload.client_id)
    if not c: raise HTTPException(400, detail="Cliente inválido")
    paid = payload.cash_amount + payload.transfer_amount + payload.other_amount + payload.debt_collected
    debt_generated = max(0, payload.total_to_collect - paid)
    p = Payment(payment_code=dated_code(db, Payment, "payment_code", "COB"), payment_date=now_date(), payment_time=now_time(), client_id=c.id, order_id=payload.order_id, day_id=payload.day_id, round_id=payload.round_id, unit_id=payload.unit_id, total_order=payload.total_order, previous_debt=payload.previous_debt, total_to_collect=payload.total_to_collect, cash_amount=payload.cash_amount, transfer_amount=payload.transfer_amount, other_amount=payload.other_amount, debt_generated=debt_generated, debt_collected=payload.debt_collected, main_method=main_method(payload.cash_amount, payload.transfer_amount, payload.other_amount), created_by=user.full_name, notes=payload.notes)
    db.add(p); db.flush()
    c.current_debt = max(0, (c.current_debt or 0) - payload.debt_collected) + debt_generated
    audit(db, user, "REGISTRAR_COBRO", "COBROS", p.payment_code)
    db.commit(); db.refresh(p)
    return p

@router.get("/payments")
def list_payments(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(Payment).order_by(Payment.id.desc()).limit(300).all()

@router.get("/account-movements")
def list_account_movements(client_id: int | None = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    q = db.query(AccountMovement)
    if client_id: q = q.filter_by(client_id=client_id)
    return q.order_by(AccountMovement.id.desc()).limit(300).all()

def main_method(cash, transfer, other):
    values = [("EFECTIVO", cash), ("TRANSFERENCIA", transfer), ("OTRO", other)]
    values = [(k, v or 0) for k, v in values]
    if sum(1 for _, v in values if v > 0) > 1: return "COMBINADO"
    return max(values, key=lambda x: x[1])[0] if max(v for _, v in values) > 0 else "SIN_PAGO"

def order_payload(o: Order):
    return {
        "id": o.id, "order_code": o.order_code, "created_date": o.created_date, "created_time": o.created_time,
        "delivery_date": o.delivery_date, "day_id": o.day_id, "round_id": o.round_id,
        "client_id": o.client_id, "client_name": o.client.name if o.client else None,
        "phone": o.client.phone if o.client else None, "address": o.client.address if o.client else None, "zone": o.client.zone if o.client else None,
        "product_id": o.product_id, "product_name": o.product.name if o.product else None,
        "quantity": o.quantity, "unit_price": o.unit_price, "total_order": o.total_order,
        "previous_debt": o.previous_debt, "total_to_collect": o.total_to_collect,
        "unit_id": o.unit_id, "unit_name": o.unit.name if o.unit else None, "status": o.status, "origin": o.origin,
        "requires_review": o.requires_review, "created_by": o.created_by, "confirmed_by": o.confirmed_by,
        "rescheduled_date": o.rescheduled_date, "cancellation_reason": o.cancellation_reason, "notes": o.notes,
    }

def recompute_day(db: Session, day: OperationalDay):
    if not day: return
    rounds = db.query(DeliveryRound).filter_by(day_id=day.id).all()
    payments = db.query(Payment).filter_by(day_id=day.id).all()
    day.total_rounds = len(rounds)
    day.total_bottles_sold = sum(r.bottles_sold for r in rounds)
    day.total_cash = sum(p.cash_amount for p in payments)
    day.total_transfer = sum(p.transfer_amount for p in payments)
    day.total_debt_generated = sum(p.debt_generated for p in payments)
    day.total_debt_collected = sum(p.debt_collected for p in payments)
