"""Точка входа API магазина ООО «Обувь».  Запуск: python -m app.main"""
import logging

import pymssql
import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .routers import auth, orders, products

log = logging.getLogger("obuv")

app = FastAPI(title="API магазина ООО «Обувь»", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.CORS_ORIGIN],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth.router)
app.include_router(products.router)
app.include_router(orders.router)

config.UPLOAD_DIR.mkdir(exist_ok=True)
app.mount("/api/images", StaticFiles(directory=config.UPLOAD_DIR), name="images")

FIELD_NAMES = {
    "login": "Логин", "password": "Пароль", "article": "Артикул", "name": "Наименование",
    "price": "Цена", "discount": "Скидка", "amount": "Количество", "description": "Описание",
    "order_date": "Дата заказа", "delivery_date": "Дата доставки", "items": "Состав заказа",
}


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, error: RequestValidationError):
    """Ошибки проверки данных: понятный текст вместо технического."""
    messages = []
    for item in error.errors():
        if item["type"] == "value_error":
            messages.append(str(item["ctx"]["error"]))
        else:
            field = next((str(p) for p in reversed(item["loc"]) if isinstance(p, str)), "")
            messages.append(f"Проверьте поле «{FIELD_NAMES.get(field, field)}»")
    return JSONResponse(status_code=422, content={"detail": ". ".join(dict.fromkeys(messages)) + "."})


@app.exception_handler(pymssql.OperationalError)
async def database_error(_: Request, error: pymssql.OperationalError):
    """Нет связи с базой или запрос не выполнен: подробности только в журнал."""
    log.error("Ошибка базы данных: %s", error)
    return JSONResponse(status_code=503, content={"detail": "База данных недоступна. Повторите попытку позже."})


@app.exception_handler(Exception)
async def unexpected_error(_: Request, error: Exception):
    log.exception("Необработанная ошибка", exc_info=error)
    return JSONResponse(status_code=500, content={"detail": "Внутренняя ошибка сервера."})


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000)
