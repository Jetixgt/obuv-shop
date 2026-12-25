"""Модели входных данных. Проверка выполняется до обращения к базе."""
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class LoginIn(BaseModel):
    login: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=72)


class ProductIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    article: str = Field(min_length=1, max_length=20, pattern=r"^[A-Za-zА-Яа-яЁё0-9-]+$")
    name: str = Field(min_length=1, max_length=100)
    unit_id: int
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    supplier_id: int
    producer_id: int
    category_id: int
    discount: int = Field(ge=0, le=100)
    amount: int = Field(ge=0, le=1_000_000)
    description: str | None = Field(default=None, max_length=500)


class OrderItemIn(BaseModel):
    product_id: int
    amount: int = Field(gt=0, le=1000)


class OrderIn(BaseModel):
    order_date: date
    delivery_date: date
    dp_id: int
    client_id: int
    status_id: int
    items: list[OrderItemIn] = Field(min_length=1)

    @model_validator(mode="after")
    def check_order(self):
        if self.delivery_date < self.order_date:
            raise ValueError("Дата доставки не может быть раньше даты заказа")
        ids = [item.product_id for item in self.items]
        if len(ids) != len(set(ids)):
            raise ValueError("Один и тот же товар указан в заказе дважды")
        return self
