from datetime import datetime, date, time
from sqlalchemy import (
    Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

class Role(Base, TimestampMixin):
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255))

class Permission(Base, TimestampMixin):
    __tablename__ = "permissions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255))

class RolePermission(Base, TimestampMixin):
    __tablename__ = "role_permissions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)
    permission_id: Mapped[int] = mapped_column(ForeignKey("permissions.id"), nullable=False)
    __table_args__ = (UniqueConstraint("role_id", "permission_id", name="uq_role_permission"),)

class Unit(Base, TimestampMixin):
    __tablename__ = "units"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    unit_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)  # UNI-001
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    type: Mapped[str] = mapped_column(String(50), default="MOTO")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    responsible_1: Mapped[str | None] = mapped_column(String(120))
    responsible_2: Mapped[str | None] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text)

class Employee(Base, TimestampMixin):
    __tablename__ = "employees"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(80))
    role: Mapped[str | None] = mapped_column(String(80))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    payment_type: Mapped[str] = mapped_column(String(30), default="POR_DIA")
    daily_wage: Mapped[float] = mapped_column(Float, default=0)
    hourly_wage: Mapped[float] = mapped_column(Float, default=0)
    default_start_time: Mapped[str | None] = mapped_column(String(5), default="08:00")
    default_end_time: Mapped[str | None] = mapped_column(String(5), default="17:00")
    unit_id: Mapped[int | None] = mapped_column(ForeignKey("units.id"))
    start_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)

class User(Base, TimestampMixin):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)
    unit_id: Mapped[int | None] = mapped_column(ForeignKey("units.id"))
    employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"))
    password_hash: Mapped[str | None] = mapped_column(String(255))
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    permission_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime)
    role = relationship("Role")
    unit = relationship("Unit")
    employee = relationship("Employee")

class Product(Base, TimestampMixin):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="BIDON")
    capacity_liters: Mapped[float] = mapped_column(Float, default=20)
    base_price: Mapped[float] = mapped_column(Float, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    notes: Mapped[str | None] = mapped_column(Text)

class Client(Base, TimestampMixin):
    __tablename__ = "clients"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(80))
    whatsapp: Mapped[str | None] = mapped_column(String(80))
    address: Mapped[str | None] = mapped_column(String(255))
    locality: Mapped[str | None] = mapped_column(String(120))
    zone: Mapped[str | None] = mapped_column(String(80))
    address_reference: Mapped[str | None] = mapped_column(String(255))
    special_price: Mapped[float] = mapped_column(Float, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    current_debt: Mapped[float] = mapped_column(Float, default=0)
    registration_date: Mapped[date | None] = mapped_column(Date)
    last_purchase_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)

class OperationalDay(Base, TimestampMixin):
    __tablename__ = "operational_days"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    day_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    work_date: Mapped[date] = mapped_column(Date, unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="ABIERTO")
    opening_time: Mapped[str | None] = mapped_column(String(5))
    closing_time: Mapped[str | None] = mapped_column(String(5))
    opened_by: Mapped[str | None] = mapped_column(String(120))
    closed_by: Mapped[str | None] = mapped_column(String(120))
    closing_reason: Mapped[str | None] = mapped_column(String(80))
    closing_notes: Mapped[str | None] = mapped_column(Text)
    had_delivery: Mapped[bool] = mapped_column(Boolean, default=True)
    total_rounds: Mapped[int] = mapped_column(Integer, default=0)
    total_bottles_sold: Mapped[int] = mapped_column(Integer, default=0)
    total_cash: Mapped[float] = mapped_column(Float, default=0)
    total_transfer: Mapped[float] = mapped_column(Float, default=0)
    total_debt_generated: Mapped[float] = mapped_column(Float, default=0)
    total_debt_collected: Mapped[float] = mapped_column(Float, default=0)

class DeliveryRound(Base, TimestampMixin):
    __tablename__ = "delivery_rounds"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    round_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    day_id: Mapped[int] = mapped_column(ForeignKey("operational_days.id"), nullable=False)
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"), nullable=False)
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="ABIERTA")
    start_time: Mapped[str | None] = mapped_column(String(5))
    end_time: Mapped[str | None] = mapped_column(String(5))
    bottles_loaded: Mapped[int] = mapped_column(Integer, default=0)
    bottles_sold: Mapped[int] = mapped_column(Integer, default=0)
    bottles_returned: Mapped[int] = mapped_column(Integer, default=0)
    bottles_broken: Mapped[int] = mapped_column(Integer, default=0)
    bottles_to_review: Mapped[int] = mapped_column(Integer, default=0)
    difference: Mapped[int] = mapped_column(Integer, default=0)
    total_cash: Mapped[float] = mapped_column(Float, default=0)
    total_transfer: Mapped[float] = mapped_column(Float, default=0)
    total_debt_generated: Mapped[float] = mapped_column(Float, default=0)
    opened_by: Mapped[str | None] = mapped_column(String(120))
    closed_by: Mapped[str | None] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text)
    day = relationship("OperationalDay")
    unit = relationship("Unit")

class Order(Base, TimestampMixin):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    created_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_time: Mapped[str] = mapped_column(String(5), nullable=False)
    delivery_date: Mapped[date] = mapped_column(Date, nullable=False)
    day_id: Mapped[int | None] = mapped_column(ForeignKey("operational_days.id"))
    round_id: Mapped[int | None] = mapped_column(ForeignKey("delivery_rounds.id"))
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[float] = mapped_column(Float, default=0)
    total_order: Mapped[float] = mapped_column(Float, default=0)
    previous_debt: Mapped[float] = mapped_column(Float, default=0)
    total_to_collect: Mapped[float] = mapped_column(Float, default=0)
    unit_id: Mapped[int | None] = mapped_column(ForeignKey("units.id"))
    status: Mapped[str] = mapped_column(String(50), default="PENDIENTE")
    origin: Mapped[str] = mapped_column(String(50), default="ADMIN")
    requires_review: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str | None] = mapped_column(String(120))
    confirmed_by: Mapped[str | None] = mapped_column(String(120))
    rescheduled_date: Mapped[date | None] = mapped_column(Date)
    cancellation_reason: Mapped[str | None] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text)
    client = relationship("Client")
    product = relationship("Product")
    day = relationship("OperationalDay")
    round = relationship("DeliveryRound")
    unit = relationship("Unit")

class Payment(Base, TimestampMixin):
    __tablename__ = "payments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    payment_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    payment_time: Mapped[str] = mapped_column(String(5), nullable=False)
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id"))
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), nullable=False)
    day_id: Mapped[int | None] = mapped_column(ForeignKey("operational_days.id"))
    round_id: Mapped[int | None] = mapped_column(ForeignKey("delivery_rounds.id"))
    unit_id: Mapped[int | None] = mapped_column(ForeignKey("units.id"))
    total_order: Mapped[float] = mapped_column(Float, default=0)
    previous_debt: Mapped[float] = mapped_column(Float, default=0)
    total_to_collect: Mapped[float] = mapped_column(Float, default=0)
    cash_amount: Mapped[float] = mapped_column(Float, default=0)
    transfer_amount: Mapped[float] = mapped_column(Float, default=0)
    other_amount: Mapped[float] = mapped_column(Float, default=0)
    debt_generated: Mapped[float] = mapped_column(Float, default=0)
    debt_collected: Mapped[float] = mapped_column(Float, default=0)
    main_method: Mapped[str | None] = mapped_column(String(40))
    created_by: Mapped[str | None] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text)

class AccountMovement(Base, TimestampMixin):
    __tablename__ = "account_movements"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    movement_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    movement_date: Mapped[date] = mapped_column(Date, nullable=False)
    movement_time: Mapped[str] = mapped_column(String(5), nullable=False)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), nullable=False)
    movement_type: Mapped[str] = mapped_column(String(50), nullable=False)
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id"))
    payment_id: Mapped[int | None] = mapped_column(ForeignKey("payments.id"))
    debit: Mapped[float] = mapped_column(Float, default=0)
    credit: Mapped[float] = mapped_column(Float, default=0)
    resulting_balance: Mapped[float] = mapped_column(Float, default=0)
    created_by: Mapped[str | None] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text)

class BottleMovement(Base, TimestampMixin):
    __tablename__ = "bottle_movements"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    movement_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    movement_date: Mapped[date] = mapped_column(Date, nullable=False)
    movement_time: Mapped[str] = mapped_column(String(5), nullable=False)
    day_id: Mapped[int | None] = mapped_column(ForeignKey("operational_days.id"))
    round_id: Mapped[int | None] = mapped_column(ForeignKey("delivery_rounds.id"))
    unit_id: Mapped[int | None] = mapped_column(ForeignKey("units.id"))
    movement_type: Mapped[str] = mapped_column(String(60), nullable=False)
    bottle_status: Mapped[str] = mapped_column(String(50), default="OK")
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    reason: Mapped[str | None] = mapped_column(String(120))
    created_by: Mapped[str | None] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text)

class Attendance(Base, TimestampMixin):
    __tablename__ = "attendance"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    attendance_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    work_date: Mapped[date] = mapped_column(Date, nullable=False)
    day_id: Mapped[int | None] = mapped_column(ForeignKey("operational_days.id"))
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="PRESENTE")
    start_time: Mapped[str | None] = mapped_column(String(5))
    end_time: Mapped[str | None] = mapped_column(String(5))
    hours_worked: Mapped[float] = mapped_column(Float, default=0)
    theoretical_day_pay: Mapped[float] = mapped_column(Float, default=0)
    calculated_pay: Mapped[float] = mapped_column(Float, default=0)
    absence_reason: Mapped[str | None] = mapped_column(String(120))
    early_leave_reason: Mapped[str | None] = mapped_column(String(120))
    created_by: Mapped[str | None] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text)
    employee = relationship("Employee")

class Advance(Base, TimestampMixin):
    __tablename__ = "advances"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    advance_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    advance_date: Mapped[date] = mapped_column(Date, nullable=False)
    advance_time: Mapped[str] = mapped_column(String(5), nullable=False)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), nullable=False)
    amount: Mapped[float] = mapped_column(Float, default=0)
    method: Mapped[str] = mapped_column(String(40), default="EFECTIVO")
    discount_period: Mapped[str] = mapped_column(String(7))  # MM/YYYY
    status: Mapped[str] = mapped_column(String(40), default="PENDIENTE")
    created_by: Mapped[str | None] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text)
    employee = relationship("Employee")

class EmployeeDiscount(Base, TimestampMixin):
    __tablename__ = "employee_discounts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    discount_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    discount_date: Mapped[date] = mapped_column(Date, nullable=False)
    discount_time: Mapped[str] = mapped_column(String(5), nullable=False)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), nullable=False)
    discount_type: Mapped[str] = mapped_column(String(60), default="GASTO_A_DESCONTAR")
    concept: Mapped[str] = mapped_column(String(160))
    amount: Mapped[float] = mapped_column(Float, default=0)
    discount_period: Mapped[str] = mapped_column(String(7))
    status: Mapped[str] = mapped_column(String(40), default="PENDIENTE")
    created_by: Mapped[str | None] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text)
    employee = relationship("Employee")

class AppConfig(Base, TimestampMixin):
    __tablename__ = "app_config"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    value: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)

class GoogleSheetMapping(Base, TimestampMixin):
    __tablename__ = "google_sheet_mappings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    module: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    spreadsheet_url: Mapped[str | None] = mapped_column(Text)
    spreadsheet_id: Mapped[str | None] = mapped_column(String(160))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_error: Mapped[str | None] = mapped_column(Text)

class SyncStatus(Base, TimestampMixin):
    __tablename__ = "sync_status"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    module: Mapped[str] = mapped_column(String(80), nullable=False)
    table_name: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="PENDIENTE")
    records_sent: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text)

class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    log_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    log_date: Mapped[date] = mapped_column(Date, nullable=False)
    log_time: Mapped[str] = mapped_column(String(5), nullable=False)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    username: Mapped[str | None] = mapped_column(String(120))
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    module: Mapped[str] = mapped_column(String(120), nullable=False)
    record_id: Mapped[str | None] = mapped_column(String(120))
    detail: Mapped[str | None] = mapped_column(Text)
