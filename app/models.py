from datetime import date
from typing import Optional
from sqlmodel import Field, SQLModel

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    password: str
    is_admin: bool = False
    is_blocked: bool = False

class Product(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    price: int
    stock: int = 0
    is_available: bool = True

class Menu(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    price: int
    start_date: date
    end_date: date

class MenuProduct(SQLModel, table=True):
    menu_id: int = Field(foreign_key="menu.id", primary_key=True)
    product_id: int = Field(foreign_key="product.id", primary_key=True)

class Closure(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    day: date = Field(unique=True)

class Orders(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    pickup_date: date
    picked_up: bool = False

class OrderItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="orders.id")
    product_id: Optional[int] = Field(default=None, foreign_key="product.id")
    menu_id: Optional[int] = Field(default=None, foreign_key="menu.id")
    quantity: int