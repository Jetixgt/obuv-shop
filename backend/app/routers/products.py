"""Товары: просмотр для всех, поиск для менеджера, изменение для администратора."""
import uuid
from typing import Literal

import pymssql
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from .. import config
from ..database import db_cursor
from ..schemas import ProductIn
from ..security import Role, current_user, require_role

router = APIRouter(prefix="/api/products", tags=["Товары"])
admin_only = Depends(require_role(Role.ADMIN))
staff_only = Depends(require_role(Role.ADMIN, Role.MANAGER))

PRODUCT_SELECT = """
    SELECT p.id, p.article, p.name, p.price, p.discount, p.amount, p.description, p.image,
           p.unit_id, p.supplier_id, p.producer_id, p.category_id,
           un.value AS unit, s.name AS supplier, pr.name AS producer, c.name AS category,
           CAST(p.price * (100 - p.discount) / 100.0 AS DECIMAL(10,2)) AS final_price
    FROM products p
    JOIN units    un ON un.id = p.unit_id
    JOIN supplier s  ON s.id  = p.supplier_id
    JOIN producer pr ON pr.id = p.producer_id
    JOIN category c  ON c.id  = p.category_id
"""

# текст сортировки берётся только из этого словаря, а не из запроса пользователя
SORTING = {
    "name": "p.name, p.article",
    "price_asc": "final_price, p.article",
    "price_desc": "final_price DESC, p.article",
    "amount_asc": "p.amount, p.article",
    "amount_desc": "p.amount DESC, p.article",
}

MAX_IMAGE_BYTES = 3 * 1024 * 1024
IMAGE_SIGNATURES = {b"\xff\xd8\xff": ".jpg", b"\x89PNG\r\n\x1a\n": ".png"}


def _like(word: str) -> str:
    """Экранирует спецсимволы LIKE, чтобы % и _ искались как обычные знаки."""
    for char in "[%_":
        word = word.replace(char, f"[{char}]")
    return f"%{word}%"


@router.get("")
def list_products(
    search: str = "",
    supplier_id: int | None = None,
    category_id: int | None = None,
    sort: Literal["name", "price_asc", "price_desc", "amount_asc", "amount_desc"] | None = None,
    user: dict | None = Depends(current_user),
):
    uses_filters = bool(search.strip() or supplier_id or category_id or sort)
    is_staff = user is not None and user["role_id"] in (Role.ADMIN, Role.MANAGER)
    if uses_filters and not is_staff:
        raise HTTPException(403, "Поиск, фильтры и сортировка доступны менеджеру и администратору.")

    where, params = [], []
    for word in search.split():
        where.append("CONCAT_WS(' ', p.article, p.name, p.description, s.name, pr.name, c.name) LIKE %s")
        params.append(_like(word))
    if supplier_id:
        where.append("p.supplier_id = %s")
        params.append(supplier_id)
    if category_id:
        where.append("p.category_id = %s")
        params.append(category_id)

    sql = PRODUCT_SELECT
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY " + SORTING[sort or "name"]
    with db_cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.fetchall()


@router.get("/lookups", dependencies=[staff_only])
def product_lookups():
    queries = {
        "categories": "SELECT id, name FROM category ORDER BY name",
        "producers": "SELECT id, name FROM producer ORDER BY name",
        "suppliers": "SELECT id, name FROM supplier ORDER BY name",
        "units": "SELECT id, value AS name FROM units ORDER BY value",
    }
    result = {}
    with db_cursor() as cur:
        for key, sql in queries.items():
            cur.execute(sql)
            result[key] = cur.fetchall()
    return result


def _write_product(sql: str, params: tuple) -> dict | None:
    try:
        with db_cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone()
    except pymssql.IntegrityError as error:
        if error.args and error.args[0] in (2601, 2627):
            raise HTTPException(409, "Товар с таким артикулом уже существует.")
        raise HTTPException(400, "Выбрано несуществующее значение справочника.")


@router.post("", status_code=201, dependencies=[admin_only])
def create_product(body: ProductIn):
    return _write_product(
        """INSERT INTO products (article, name, unit_id, price, supplier_id, producer_id,
                                 category_id, discount, amount, description)
           OUTPUT INSERTED.id
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (body.article, body.name, body.unit_id, body.price, body.supplier_id, body.producer_id,
         body.category_id, body.discount, body.amount, body.description),
    )


@router.put("/{product_id}", dependencies=[admin_only])
def update_product(product_id: int, body: ProductIn):
    row = _write_product(
        """UPDATE products
           SET article = %s, name = %s, unit_id = %s, price = %s, supplier_id = %s, producer_id = %s,
               category_id = %s, discount = %s, amount = %s, description = %s
           OUTPUT INSERTED.id
           WHERE id = %s""",
        (body.article, body.name, body.unit_id, body.price, body.supplier_id, body.producer_id,
         body.category_id, body.discount, body.amount, body.description, product_id),
    )
    if row is None:
        raise HTTPException(404, "Товар не найден.")
    return row


@router.delete("/{product_id}", status_code=204, dependencies=[admin_only])
def delete_product(product_id: int):
    try:
        with db_cursor() as cur:
            cur.execute("DELETE FROM products OUTPUT DELETED.image WHERE id = %s", (product_id,))
            row = cur.fetchone()
    except pymssql.IntegrityError:
        raise HTTPException(409, "Нельзя удалить товар: он есть в заказах.")
    if row is None:
        raise HTTPException(404, "Товар не найден.")
    _remove_image(row["image"])


@router.post("/{product_id}/image", dependencies=[admin_only])
def upload_image(product_id: int, file: UploadFile = File(...)):
    content = file.file.read(MAX_IMAGE_BYTES + 1)
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "Размер изображения не должен превышать 3 МБ.")
    # тип определяется по первым байтам файла, расширению не доверяем
    ext = next((e for sig, e in IMAGE_SIGNATURES.items() if content.startswith(sig)), None)
    if ext is None:
        raise HTTPException(415, "Загрузите изображение в формате JPG или PNG.")

    with db_cursor() as cur:
        cur.execute("SELECT image FROM products WHERE id = %s", (product_id,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(404, "Товар не найден.")
        file_name = uuid.uuid4().hex + ext
        cur.execute("UPDATE products SET image = %s WHERE id = %s", (file_name, product_id))
        (config.UPLOAD_DIR / file_name).write_bytes(content)
    _remove_image(row["image"])
    return {"image": file_name}


def _remove_image(name: str | None) -> None:
    if name:
        path = config.UPLOAD_DIR / name
        if path.parent == config.UPLOAD_DIR and path.is_file():
            path.unlink()
