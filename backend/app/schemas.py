from datetime import date, datetime
from typing import Any
from pydantic import BaseModel, Field

class LoginRequest(BaseModel):
    username: str
    password: str = ""

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    must_change_password: bool = False
    user: dict[str, Any]

class SetPasswordRequest(BaseModel):
    new_password: str = Field(min_length=6)

class RoleOut(BaseModel):
    id: int
    name: str
    description: str | None = None
    class Config:
        from_attributes = True

class UserCreate(BaseModel):
    username: str
    full_name: str
    role_id: int
    unit_id: int | None = None
    employee_id: int | None = None
    active: bool = True
    permission_admin: bool = False

class UserUpdate(BaseModel):
    full_name: str | None = None
    role_id: int | None = None
    unit_id: int | None = None
    employee_id: int | None = None
    active: bool | None = None
    permission_admin: bool | None = None
    reset_password: bool | None = None

class UnitIn(BaseModel):
    name: str
    type: str = "MOTO"
    active: bool = True
    responsible_1: str | None = None
    responsible_2: str | None = None
    notes: str | None = None

class ProductIn(BaseModel):
    name: str
    category: str = "BIDON"
    capacity_liters: float = 20
    base_price: float = 0
    active: bool = True
    notes: str | None = None

class EmployeeIn(BaseModel):
    name: str
    phone: str | None = None
    role: str | None = None
    active: bool = True
    payment_type: str = "POR_DIA"
    daily_wage: float = 0
    hourly_wage: float = 0
    default_start_time: str | None = "08:00"
    default_end_time: str | None = "17:00"
    unit_id: int | None = None
    start_date: date | None = None
    notes: str | None = None

class ClientIn(BaseModel):
    name: str
    phone: str | None = None
    whatsapp: str | None = None
    address: str | None = None
    locality: str | None = None
    zone: str | None = None
    address_reference: str | None = None
    special_price: float = 0
    active: bool = True
    notes: str | None = None

class DayOpenRequest(BaseModel):
    work_date: date
    opening_time: str | None = None
    had_delivery: bool = True
    notes: str | None = None

class DayCloseRequest(BaseModel):
    status: str = "CERRADO"
    closing_time: str | None = None
    closing_reason: str = "FIN_DE_JORNADA"
    closing_notes: str | None = None

class RoundCreate(BaseModel):
    day_id: int
    unit_id: int
    bottles_loaded: int
    start_time: str | None = None
    notes: str | None = None

class RoundClose(BaseModel):
    end_time: str | None = None
    bottles_returned: int = 0
    bottles_broken: int = 0
    bottles_to_review: int = 0
    notes: str | None = None
    force_close_with_difference: bool = False

class OrderCreate(BaseModel):
    delivery_date: date
    client_id: int
    product_id: int
    quantity: int = 1
    unit_price: float | None = None
    unit_id: int | None = None
    day_id: int | None = None
    round_id: int | None = None
    origin: str = "ADMIN"
    requires_review: bool = False
    notes: str | None = None

class OrderUpdate(BaseModel):
    delivery_date: date | None = None
    quantity: int | None = None
    unit_price: float | None = None
    unit_id: int | None = None
    day_id: int | None = None
    round_id: int | None = None
    status: str | None = None
    requires_review: bool | None = None
    rescheduled_date: date | None = None
    cancellation_reason: str | None = None
    notes: str | None = None

class DeliverOrderRequest(BaseModel):
    round_id: int | None = None
    cash_amount: float = 0
    transfer_amount: float = 0
    other_amount: float = 0
    debt_collected: float = 0
    notes: str | None = None

class PaymentCreate(BaseModel):
    client_id: int
    order_id: int | None = None
    day_id: int | None = None
    round_id: int | None = None
    unit_id: int | None = None
    total_order: float = 0
    previous_debt: float = 0
    total_to_collect: float = 0
    cash_amount: float = 0
    transfer_amount: float = 0
    other_amount: float = 0
    debt_collected: float = 0
    notes: str | None = None

class AttendanceIn(BaseModel):
    work_date: date
    day_id: int | None = None
    employee_id: int
    status: str = "PRESENTE"
    start_time: str | None = None
    end_time: str | None = None
    absence_reason: str | None = None
    early_leave_reason: str | None = None
    notes: str | None = None

class AdvanceIn(BaseModel):
    employee_id: int
    amount: float
    method: str = "EFECTIVO"
    discount_period: str
    notes: str | None = None

class DiscountIn(BaseModel):
    employee_id: int
    discount_type: str = "GASTO_A_DESCONTAR"
    concept: str
    amount: float
    discount_period: str
    notes: str | None = None

class GoogleMappingIn(BaseModel):
    module: str
    spreadsheet_url: str
    active: bool = True
