from datetime import date
from typing import Optional
from sqlmodel import SQLModel

class LoginIn(SQLModel):
    username: str
    password: str

class PasswordChangeIn(SQLModel):
    old_password: str
    new_password: str

class UserCreateIn(SQLModel):
    username: str

class BlockIn(SQLModel):
    blocked: bool

class ProductIn(SQLModel):
    name: str
    price: int
    stock: int = 0
    is_available: bool = True

class ProductUpdateIn(SQLModel):
    name: Optional[str] = None
    price: Optional[int] = None
    stock: Optional[int] = None
    is_available: Optional[bool] = None

class MenuIn(SQLModel):
    name: str
    price: int
    start_date: date
    end_date: date
    product_ids: list[int] = []

class ClosureIn(SQLModel):
    day: date

class OrderItemIn(SQLModel):
    product_id: Optional[int] = None
    menu_id: Optional[int] = None
    quantity: int = 1

class OrderIn(SQLModel):
    pickup_date: date
    items: list[OrderItemIn]