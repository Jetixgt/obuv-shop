"""Заказы: просмотр для менеджера и администратора, изменение для администратора."""
import secrets

import pymssql
from fastapi import APIRouter, Depends, HTTPException

from ..database import db_cursor
from ..schemas import OrderIn, OrderItemIn
from ..security import Role, require_role

router = APIRouter(prefix="/api/orders", tags=["Заказы"])
admin_only = Depends(require_role(Role.ADMIN))
staff_only = Depends(require_role(Role.ADMIN, Role.MANAGER))


@router.get("", dependencies=[staff_only])
def list_orders():
    with db_cursor() as cur:
        cur.execute(
            """SELECT o.order_number, o.order_date, o.delivery_date, o.code,
                      o.dp_id, dp.address, o.status_id, st.name AS status, o.client_id,
                      CONCAT_WS(' ', u.surname, u.name, u.patronymic) AS client
               FROM orders o
               JOIN delivery_points dp ON dp.id = o.dp_id
               JOIN status st          ON st.id = o.status_id
               JOIN users u            ON u.id  = o.client_id
               ORDER BY o.order_number DESC"""
        )
        orders = cur.fetchall()
        cur.execute(
            """SELECT i.order_number, i.product_id, i.amount, p.article, p.name,
                      CAST(p.price * (100 - p.discount) / 100.0 AS DECIMAL(10,2)) AS price
               FROM order_items i JOIN products p ON p.id = i.product_id
               ORDER BY p.name"""
        )
        items = cur.fetchall()

    by_order: dict[int, list] = {}
    for item in items:
        by_order.setdefault(item.pop("order_number"), []).append(item)
    for order in orders:
        order["items"] = by_order.get(order["order_number"], [])
        order["total"] = sum(i["price"] * i["amount"] for i in order["items"])
    return orders


@router.get("/lookups", dependencies=[admin_only])
def order_lookups():
    queries = {
        "statuses": "SELECT id, name FROM status ORDER BY id",
        "points": "SELECT id, address AS name FROM delivery_points ORDER BY address",
        "clients": """SELECT id, CONCAT_WS(' ', surname, name, patronymic) AS name
                      FROM users WHERE role_id = 3 ORDER BY surname, name""",
        "products": "SELECT id, CONCAT(article, ' - ', name) AS name FROM products ORDER BY article",
    }
    result = {}
    with db_cursor() as cur:
        for key, sql in queries.items():
            cur.execute(sql)
            result[key] = cur.fetchall()
    return result


def _insert_items(cur, order_number: int, items: list[OrderItemIn]) -> None:
    for item in items:
        cur.execute(
            "INSERT INTO order_items (order_number, product_id, amount) VALUES (%s, %s, %s)",
            (order_number, item.product_id, item.amount),
        )


@router.post("", status_code=201, dependencies=[admin_only])
def create_order(body: OrderIn):
    code = secrets.randbelow(900) + 100
    try:
        with db_cursor() as cur:  # заказ и его состав сохраняются одной транзакцией
            cur.execute(
                """INSERT INTO orders (order_date, delivery_date, dp_id, client_id, code, status_id)
                   OUTPUT INSERTED.order_number
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (body.order_date, body.delivery_date, body.dp_id, body.client_id, code, body.status_id),
            )
            number = cur.fetchone()["order_number"]
            _insert_items(cur, number, body.items)
    except pymssql.IntegrityError:
        raise HTTPException(400, "Проверьте клиента, пункт выдачи, статус и товары.")
    return {"order_number": number, "code": code}


@router.put("/{order_number}", dependencies=[admin_only])
def update_order(order_number: int, body: OrderIn):
    try:
        with db_cursor() as cur:
            cur.execute(
                """UPDATE orders SET order_date = %s, delivery_date = %s, dp_id = %s,
                                     client_id = %s, status_id = %s
                   WHERE order_number = %s""",
                (body.order_date, body.delivery_date, body.dp_id, body.client_id,
                 body.status_id, order_number),
            )
            if cur.rowcount == 0:
                raise HTTPException(404, "Заказ не найден.")
            cur.execute("DELETE FROM order_items WHERE order_number = %s", (order_number,))
            _insert_items(cur, order_number, body.items)
    except pymssql.IntegrityError:
        raise HTTPException(400, "Проверьте клиента, пункт выдачи, статус и товары.")
    return {"order_number": order_number}


@router.delete("/{order_number}", status_code=204, dependencies=[admin_only])
def delete_order(order_number: int):
    with db_cursor() as cur:
        cur.execute("DELETE FROM orders WHERE order_number = %s", (order_number,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Заказ не найден.")
