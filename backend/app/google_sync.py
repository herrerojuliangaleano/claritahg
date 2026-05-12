import json
import re
from pathlib import Path
from typing import Any
from datetime import date, datetime
from fastapi import HTTPException
from sqlalchemy.orm import Session
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from .config import GOOGLE_CREDENTIALS_PATH, GOOGLE_TOKEN_PATH, settings
from .models import *
from .utils import format_date_ar

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.file",
]
CLIENT_SECRET_FILE = GOOGLE_CREDENTIALS_PATH
TOKEN_FILE = GOOGLE_TOKEN_PATH

SHEET_SCHEMAS: dict[str, dict[str, list[str]]] = {
    "CLIENTES": {
        "CLIENTES": ["cliente_id", "nombre", "telefono", "whatsapp", "direccion", "localidad", "zona", "referencia_direccion", "precio_especial", "activo", "deuda_actual", "fecha_alta", "ultima_compra", "observaciones", "actualizado_en"],
        "CUENTA_CORRIENTE": ["movimiento_id", "fecha", "hora", "cliente_id", "cliente_nombre", "tipo_movimiento", "pedido_id", "cobro_id", "debe", "haber", "saldo_resultante", "cargado_por", "observaciones", "actualizado_en"],
        "RESUMEN_CLIENTES": ["cliente_id", "cliente_nombre", "total_pedidos", "total_bidones", "total_comprado", "total_pagado", "deuda_actual", "ultima_compra", "promedio_mensual", "forma_pago_frecuente"],
        "CLIENTES_DEUDORES": ["cliente_id", "cliente_nombre", "telefono", "direccion", "deuda_actual", "ultima_compra", "observaciones"],
        "CLIENTES_FRECUENTES": ["cliente_id", "cliente_nombre", "total_pedidos", "total_bidones", "promedio_mensual", "ultima_compra"],
    },
    "OPERACION": {
        "DIAS_OPERATIVOS": ["dia_id", "fecha", "estado", "hora_apertura", "hora_cierre", "abierto_por", "cerrado_por", "motivo_cierre", "observaciones_cierre", "hubo_reparto", "total_vueltas", "total_bidones_vendidos", "total_efectivo", "total_transferencia", "total_deuda_generada", "total_deuda_cobrada", "actualizado_en"],
        "VUELTAS_REPARTO": ["vuelta_id", "dia_id", "fecha", "unidad_id", "numero_vuelta", "estado", "hora_salida", "hora_regreso", "bidones_cargados", "bidones_vendidos", "bidones_devueltos", "bidones_rotos", "bidones_a_revisar", "diferencia", "total_efectivo", "total_transferencia", "total_deuda_generada", "abierta_por", "cerrada_por", "observaciones", "actualizado_en"],
        "PEDIDOS": ["pedido_id", "fecha_carga", "hora_carga", "fecha_entrega", "dia_id", "vuelta_id", "cliente_id", "cliente_nombre", "telefono", "direccion", "zona", "producto_id", "producto_nombre", "cantidad", "precio_unitario", "total_pedido", "deuda_anterior", "total_a_cobrar", "unidad_id", "estado", "origen_pedido", "requiere_revision", "cargado_por", "confirmado_por", "fecha_reprogramada", "motivo_cancelacion", "observaciones", "actualizado_en"],
        "COBROS": ["cobro_id", "fecha", "hora", "pedido_id", "cliente_id", "dia_id", "vuelta_id", "unidad_id", "total_pedido", "deuda_anterior", "total_a_cobrar", "pago_efectivo", "pago_transferencia", "pago_otro", "deuda_generada", "deuda_cobrada", "metodo_principal", "cargado_por", "observaciones", "actualizado_en"],
        "MOVIMIENTOS_BIDONES": ["movimiento_id", "fecha", "hora", "dia_id", "vuelta_id", "unidad_id", "tipo_movimiento", "estado_bidon", "cantidad", "motivo", "cargado_por", "observaciones", "actualizado_en"],
        "RESUMEN_DIARIO": ["fecha", "dia_id", "estado", "total_vueltas", "total_pedidos", "pedidos_entregados", "pedidos_cancelados", "pedidos_reprogramados", "bidones_cargados", "bidones_vendidos", "bidones_devueltos", "bidones_rotos", "bidones_a_revisar", "total_efectivo", "total_transferencia", "total_deuda_generada", "total_deuda_cobrada", "observaciones"],
    },
    "EMPLEADOS": {
        "EMPLEADOS": ["empleado_id", "nombre", "telefono", "rol", "activo", "tipo_pago", "sueldo_por_dia", "sueldo_por_hora", "horario_entrada", "horario_salida", "unidad_id", "fecha_alta", "observaciones", "actualizado_en"],
        "ASISTENCIA": ["asistencia_id", "fecha", "dia_id", "empleado_id", "empleado_nombre", "estado", "hora_entrada", "hora_salida", "horas_trabajadas", "pago_teorico_dia", "pago_calculado", "motivo_falta", "motivo_salida_temprana", "cargado_por", "observaciones", "actualizado_en"],
        "ADELANTOS": ["adelanto_id", "fecha", "hora", "empleado_id", "empleado_nombre", "monto", "metodo", "periodo_descuento", "estado", "cargado_por", "observaciones", "actualizado_en"],
        "DESCUENTOS_EMPLEADOS": ["descuento_id", "fecha", "hora", "empleado_id", "empleado_nombre", "tipo_descuento", "concepto", "monto", "periodo_descuento", "estado", "cargado_por", "observaciones", "actualizado_en"],
        "PRELIQUIDACION": ["periodo", "empleado_id", "empleado_nombre", "dias_presentes", "dias_ausentes", "horas_trabajadas", "sueldo_bruto_calculado", "adelantos", "descuentos", "total_a_pagar", "observaciones", "actualizado_en"],
        "NOVEDADES_EMPLEADOS": ["novedad_id", "fecha", "empleado_id", "empleado_nombre", "tipo", "impacta_pago", "detalle", "cargado_por", "actualizado_en"],
        "RESUMEN_EMPLEADOS": ["periodo", "empleado_id", "empleado_nombre", "dias_presentes", "dias_ausentes", "horas_trabajadas", "adelantos", "descuentos", "total_estimado"],
    },
    "REPORTES": {
        "RESUMEN_MENSUAL": ["periodo", "dias_abiertos", "dias_cerrados_antes", "dias_no_abiertos", "total_pedidos", "total_bidones_vendidos", "total_efectivo", "total_transferencia", "total_deuda_generada", "total_deuda_cobrada", "clientes_activos", "total_adelantos", "total_descuentos", "observaciones"],
        "VENTAS_POR_VUELTA": ["fecha", "vuelta_id", "unidad", "bidones_cargados", "bidones_vendidos", "efectividad", "efectivo", "transferencia", "deuda"],
        "VENTAS_POR_CLIENTE": ["periodo", "cliente_id", "cliente_nombre", "total_pedidos", "bidones", "total_comprado", "deuda_actual"],
        "DEUDA_CLIENTES": ["cliente_id", "cliente_nombre", "deuda_actual", "ultima_compra", "telefono", "direccion"],
        "ASISTENCIA_MENSUAL": ["periodo", "empleado_id", "empleado_nombre", "presentes", "ausentes", "horas", "adelantos", "descuentos"],
        "CAJA_MENSUAL": ["periodo", "efectivo", "transferencia", "deuda_generada", "deuda_cobrada", "total"],
        "BIDONES_CONTROL": ["periodo", "cargados", "vendidos", "devueltos", "rotos", "a_revisar", "diferencia"],
        "PRODUCTIVIDAD": ["periodo", "vueltas", "bidones_por_vuelta", "ventas_por_dia", "dias_abiertos"],
        "CIERRES_MOTIVOS": ["periodo", "motivo", "cantidad", "observaciones"],
    },
    "CONFIG_AUDITORIA": {
        "USUARIOS": ["usuario_id", "username", "nombre", "rol", "unidad_id", "empleado_id", "activo", "permiso_admin", "requiere_cambio_password", "ultimo_login", "actualizado_en"],
        "ROLES": ["rol_id", "nombre", "descripcion", "actualizado_en"],
        "PERMISOS": ["permiso_id", "codigo", "descripcion", "actualizado_en"],
        "ROLES_PERMISOS": ["rol", "permiso", "actualizado_en"],
        "EMPLEADOS_USUARIOS": ["empleado_id", "empleado_nombre", "usuario_id", "username", "rol_usuario", "unidad_id", "activo", "actualizado_en"],
        "UNIDADES_REPARTO": ["unidad_id", "nombre", "tipo", "activa", "responsable_1", "responsable_2", "observaciones", "actualizado_en"],
        "PRODUCTOS": ["producto_id", "nombre_producto", "categoria", "capacidad_litros", "precio_base", "activo", "observaciones", "actualizado_en"],
        "CONFIG_PUBLICA": ["clave", "valor", "descripcion", "actualizado_en"],
        "GOOGLE_SHEETS_CONFIG": ["modulo", "spreadsheet_url", "spreadsheet_id", "activo", "ultimo_sync", "ultimo_error", "actualizado_en"],
        "LOG_ACCIONES": ["log_id", "fecha", "hora", "usuario_id", "usuario_nombre", "accion", "modulo", "registro_id", "detalle", "actualizado_en"],
        "SYNC_STATUS": ["sync_id", "fecha", "hora", "modulo", "tabla", "estado", "registros_enviados", "error", "actualizado_en"],
    },
}

def extract_spreadsheet_id(url: str) -> str:
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", url or "")
    if match:
        return match.group(1)
    if url and "/" not in url and len(url) > 20:
        return url
    raise ValueError("No pude extraer el spreadsheet_id del link")

def save_client_secret(content: bytes):
    CLIENT_SECRET_FILE.write_bytes(content)

def credentials_ready() -> bool:
    return CLIENT_SECRET_FILE.exists()

def token_ready() -> bool:
    return TOKEN_FILE.exists()

def get_flow() -> Flow:
    if not CLIENT_SECRET_FILE.exists():
        raise HTTPException(400, detail="Primero subí credentials.json")
    redirect_uri = f"{settings.public_backend_url.rstrip('/')}/api/google/oauth/callback"
    flow = Flow.from_client_secrets_file(str(CLIENT_SECRET_FILE), scopes=SCOPES, redirect_uri=redirect_uri)
    return flow

def build_auth_url() -> str:
    flow = get_flow()
    auth_url, _ = flow.authorization_url(access_type="offline", include_granted_scopes="true", prompt="consent")
    return auth_url

def fetch_token_from_code(code: str):
    flow = get_flow()
    flow.fetch_token(code=code)
    creds = flow.credentials
    TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")

def get_sheets_service():
    if not TOKEN_FILE.exists():
        raise HTTPException(400, detail="Google OAuth todavía no tiene token")
    creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    return build("sheets", "v4", credentials=creds)

def ensure_sheet_structure(spreadsheet_id: str, module: str) -> dict[str, Any]:
    service = get_sheets_service()
    schemas = SHEET_SCHEMAS[module]
    meta = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
    existing_titles = {s["properties"]["title"] for s in meta.get("sheets", [])}
    requests = []
    created = []
    for title in schemas.keys():
        if title not in existing_titles:
            requests.append({"addSheet": {"properties": {"title": title}}})
            created.append(title)
    if requests:
        service.spreadsheets().batchUpdate(spreadsheetId=spreadsheet_id, body={"requests": requests}).execute()
    updated_headers = []
    for title, headers in schemas.items():
        range_name = f"'{title}'!A1:{chr(64+min(len(headers),26))}1" if len(headers) <= 26 else f"'{title}'!A1:ZZ1"
        service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f"'{title}'!A1",
            valueInputOption="RAW",
            body={"values": [headers]},
        ).execute()
        updated_headers.append(title)
    return {"created_sheets": created, "updated_headers": updated_headers}

def normalize_value(v: Any) -> Any:
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.strftime("%d/%m/%Y %H:%M")
    if isinstance(v, date):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, bool):
        return "SI" if v else "NO"
    return v

def values_update_or_append(service, spreadsheet_id: str, sheet_name: str, key_values: list[list[Any]]):
    if not key_values:
        return 0
    current = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"'{sheet_name}'!A:ZZ",
    ).execute().get("values", [])
    existing = {}
    for idx, row in enumerate(current[1:], start=2):
        if row and row[0]:
            existing[str(row[0])] = idx
    updated = 0
    append_rows = []
    for row in key_values:
        key = str(row[0])
        if key in existing:
            service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range=f"'{sheet_name}'!A{existing[key]}",
                valueInputOption="RAW",
                body={"values": [row]},
            ).execute()
            updated += 1
        else:
            append_rows.append(row)
    if append_rows:
        service.spreadsheets().values().append(
            spreadsheetId=spreadsheet_id,
            range=f"'{sheet_name}'!A1",
            valueInputOption="RAW",
            insertDataOption="INSERT_ROWS",
            body={"values": append_rows},
        ).execute()
        updated += len(append_rows)
    return updated

# Mappers from DB to sheet rows

def client_rows(db: Session):
    return [[c.client_code, c.name, c.phone, c.whatsapp, c.address, c.locality, c.zone, c.address_reference, c.special_price, c.active, c.current_debt, c.registration_date, c.last_purchase_date, c.notes, c.updated_at] for c in db.query(Client).all()]

def account_rows(db: Session):
    rows=[]
    for m in db.query(AccountMovement).all():
        c=db.get(Client,m.client_id)
        order=db.get(Order,m.order_id) if m.order_id else None
        pay=db.get(Payment,m.payment_id) if m.payment_id else None
        rows.append([m.movement_code,m.movement_date,m.movement_time,c.client_code if c else "",c.name if c else "",m.movement_type,order.order_code if order else "",pay.payment_code if pay else "",m.debit,m.credit,m.resulting_balance,m.created_by,m.notes,m.updated_at])
    return rows

def days_rows(db):
    return [[d.day_code,d.work_date,d.status,d.opening_time,d.closing_time,d.opened_by,d.closed_by,d.closing_reason,d.closing_notes,d.had_delivery,d.total_rounds,d.total_bottles_sold,d.total_cash,d.total_transfer,d.total_debt_generated,d.total_debt_collected,d.updated_at] for d in db.query(OperationalDay).all()]

def rounds_rows(db):
    rows=[]
    for r in db.query(DeliveryRound).all():
        day=db.get(OperationalDay,r.day_id); unit=db.get(Unit,r.unit_id)
        rows.append([r.round_code,day.day_code if day else "",day.work_date if day else "",unit.unit_code if unit else "",r.round_number,r.status,r.start_time,r.end_time,r.bottles_loaded,r.bottles_sold,r.bottles_returned,r.bottles_broken,r.bottles_to_review,r.difference,r.total_cash,r.total_transfer,r.total_debt_generated,r.opened_by,r.closed_by,r.notes,r.updated_at])
    return rows

def orders_rows(db):
    rows=[]
    for o in db.query(Order).all():
        c=db.get(Client,o.client_id); p=db.get(Product,o.product_id); day=db.get(OperationalDay,o.day_id) if o.day_id else None; rnd=db.get(DeliveryRound,o.round_id) if o.round_id else None; unit=db.get(Unit,o.unit_id) if o.unit_id else None
        rows.append([o.order_code,o.created_date,o.created_time,o.delivery_date,day.day_code if day else "",rnd.round_code if rnd else "",c.client_code if c else "",c.name if c else "",c.phone if c else "",c.address if c else "",c.zone if c else "",p.product_code if p else "",p.name if p else "",o.quantity,o.unit_price,o.total_order,o.previous_debt,o.total_to_collect,unit.unit_code if unit else "",o.status,o.origin,o.requires_review,o.created_by,o.confirmed_by,o.rescheduled_date,o.cancellation_reason,o.notes,o.updated_at])
    return rows

def payments_rows(db):
    rows=[]
    for p in db.query(Payment).all():
        c=db.get(Client,p.client_id); order=db.get(Order,p.order_id) if p.order_id else None; day=db.get(OperationalDay,p.day_id) if p.day_id else None; rnd=db.get(DeliveryRound,p.round_id) if p.round_id else None; unit=db.get(Unit,p.unit_id) if p.unit_id else None
        rows.append([p.payment_code,p.payment_date,p.payment_time,order.order_code if order else "",c.client_code if c else "",day.day_code if day else "",rnd.round_code if rnd else "",unit.unit_code if unit else "",p.total_order,p.previous_debt,p.total_to_collect,p.cash_amount,p.transfer_amount,p.other_amount,p.debt_generated,p.debt_collected,p.main_method,p.created_by,p.notes,p.updated_at])
    return rows

def bottle_rows(db):
    rows=[]
    for b in db.query(BottleMovement).all():
        day=db.get(OperationalDay,b.day_id) if b.day_id else None; rnd=db.get(DeliveryRound,b.round_id) if b.round_id else None; unit=db.get(Unit,b.unit_id) if b.unit_id else None
        rows.append([b.movement_code,b.movement_date,b.movement_time,day.day_code if day else "",rnd.round_code if rnd else "",unit.unit_code if unit else "",b.movement_type,b.bottle_status,b.quantity,b.reason,b.created_by,b.notes,b.updated_at])
    return rows

def employee_rows(db):
    rows=[]
    for e in db.query(Employee).all():
        unit=db.get(Unit,e.unit_id) if e.unit_id else None
        rows.append([e.employee_code,e.name,e.phone,e.role,e.active,e.payment_type,e.daily_wage,e.hourly_wage,e.default_start_time,e.default_end_time,unit.unit_code if unit else "",e.start_date,e.notes,e.updated_at])
    return rows

def attendance_rows(db):
    rows=[]
    for a in db.query(Attendance).all():
        e=db.get(Employee,a.employee_id); day=db.get(OperationalDay,a.day_id) if a.day_id else None
        rows.append([a.attendance_code,a.work_date,day.day_code if day else "",e.employee_code if e else "",e.name if e else "",a.status,a.start_time,a.end_time,a.hours_worked,a.theoretical_day_pay,a.calculated_pay,a.absence_reason,a.early_leave_reason,a.created_by,a.notes,a.updated_at])
    return rows

def advances_rows(db):
    rows=[]
    for a in db.query(Advance).all():
        e=db.get(Employee,a.employee_id)
        rows.append([a.advance_code,a.advance_date,a.advance_time,e.employee_code if e else "",e.name if e else "",a.amount,a.method,a.discount_period,a.status,a.created_by,a.notes,a.updated_at])
    return rows

def discounts_rows(db):
    rows=[]
    for d in db.query(EmployeeDiscount).all():
        e=db.get(Employee,d.employee_id)
        rows.append([d.discount_code,d.discount_date,d.discount_time,e.employee_code if e else "",e.name if e else "",d.discount_type,d.concept,d.amount,d.discount_period,d.status,d.created_by,d.notes,d.updated_at])
    return rows

def users_rows(db):
    rows=[]
    for u in db.query(User).all():
        role=db.get(Role,u.role_id); unit=db.get(Unit,u.unit_id) if u.unit_id else None; emp=db.get(Employee,u.employee_id) if u.employee_id else None
        rows.append([u.user_code,u.username,u.full_name,role.name if role else "",unit.unit_code if unit else "",emp.employee_code if emp else "",u.active,u.permission_admin,u.must_change_password,u.last_login_at,u.updated_at])
    return rows

def roles_rows(db):
    return [[r.id,r.name,r.description,r.updated_at] for r in db.query(Role).all()]

def perms_rows(db):
    return [[p.id,p.code,p.description,p.updated_at] for p in db.query(Permission).all()]

def units_rows(db):
    return [[u.unit_code,u.name,u.type,u.active,u.responsible_1,u.responsible_2,u.notes,u.updated_at] for u in db.query(Unit).all()]

def products_rows(db):
    return [[p.product_code,p.name,p.category,p.capacity_liters,p.base_price,p.active,p.notes,p.updated_at] for p in db.query(Product).all()]

def config_rows(db):
    return [[c.key,c.value,c.description,c.updated_at] for c in db.query(AppConfig).all()]

def mappings_rows(db):
    return [[m.module,m.spreadsheet_url,m.spreadsheet_id,m.active,m.last_sync_at,m.last_error,m.updated_at] for m in db.query(GoogleSheetMapping).all()]

def audit_rows(db):
    return [[l.log_code,l.log_date,l.log_time,l.user_id,l.username,l.action,l.module,l.record_id,l.detail,l.updated_at] for l in db.query(AuditLog).all()]

def sync_status_rows(db):
    return [[s.id, datetime.now().date(), datetime.now().strftime('%H:%M'), s.module, s.table_name, s.status, s.records_sent, s.error, s.updated_at] for s in db.query(SyncStatus).all()]

SYNC_TABLES = {
    "CLIENTES": {"CLIENTES": client_rows, "CUENTA_CORRIENTE": account_rows},
    "OPERACION": {"DIAS_OPERATIVOS": days_rows, "VUELTAS_REPARTO": rounds_rows, "PEDIDOS": orders_rows, "COBROS": payments_rows, "MOVIMIENTOS_BIDONES": bottle_rows},
    "EMPLEADOS": {"EMPLEADOS": employee_rows, "ASISTENCIA": attendance_rows, "ADELANTOS": advances_rows, "DESCUENTOS_EMPLEADOS": discounts_rows},
    "CONFIG_AUDITORIA": {"USUARIOS": users_rows, "ROLES": roles_rows, "PERMISOS": perms_rows, "UNIDADES_REPARTO": units_rows, "PRODUCTOS": products_rows, "CONFIG_PUBLICA": config_rows, "GOOGLE_SHEETS_CONFIG": mappings_rows, "LOG_ACCIONES": audit_rows, "SYNC_STATUS": sync_status_rows},
}

def sync_module(db: Session, module: str) -> dict[str, Any]:
    mapping = db.query(GoogleSheetMapping).filter_by(module=module).first()
    if not mapping or not mapping.spreadsheet_id:
        raise HTTPException(400, detail=f"No hay Google Sheet configurado para {module}")
    service = get_sheets_service()
    ensure_sheet_structure(mapping.spreadsheet_id, module)
    results = {}
    for sheet_name, fn in SYNC_TABLES.get(module, {}).items():
        rows = [[normalize_value(v) for v in row] for row in fn(db)]
        sent = values_update_or_append(service, mapping.spreadsheet_id, sheet_name, rows)
        results[sheet_name] = sent
        db.add(SyncStatus(module=module, table_name=sheet_name, status="SINCRONIZADO", records_sent=sent))
    mapping.last_sync_at = datetime.utcnow()
    mapping.last_error = None
    db.commit()
    return {"module": module, "tables": results}
