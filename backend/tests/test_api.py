"""Проверка API на работающем сервере: роли, поиск, изменение данных, обработка ошибок.

Запуск из папки backend:  python -m unittest tests.test_api -v
Логины и пароли берутся из файла задания database/data/user_import.xlsx, в коде их нет.
Созданные тестами товары и заказы удаляются.
"""
import json
import struct
import sys
import unittest
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "database"))
from import_data import read_book  # noqa: E402

from app import config  # noqa: E402

BASE = "http://127.0.0.1:8000/api"
BOOK = read_book(str(ROOT / "database" / "data" / "user_import.xlsx"))


def call(method, path, token=None, body=None, raw=None, content_type="application/json"):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    request = urllib.request.Request(BASE + path, data=data, method=method)
    if data is not None:
        request.add_header("Content-Type", content_type)
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            text = response.read()
            return response.status, json.loads(text) if text else None
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def sign_in(role_id):
    user = next(u for u in BOOK["users"] if float(u["role_id"]) == role_id)
    status, data = call("POST", "/auth/login", body={"login": user["login"], "password": user["pass"]})
    assert status == 200, data
    return data["token"]


def query(**params):
    return "/products?" + urllib.parse.urlencode(params)


def upload(content):
    head = b'--b\r\nContent-Disposition: form-data; name="file"; filename="a.jpg"\r\n\r\n'
    return dict(raw=head + content + b"\r\n--b--\r\n", content_type="multipart/form-data; boundary=b")


def png(width, height):
    return b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" + struct.pack(">II", width, height)


def jpg(width, height):
    return b"\xff\xd8\xff\xe0\0\x04\0\0\xff\xc0\0\x11\x08" + struct.pack(">HH", height, width) + b"\0" * 12


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin, cls.manager, cls.client = sign_in(1), sign_in(2), sign_in(3)
        cls.product = {"article": "TEST-001", "name": "Проверка", "unit_id": 1, "price": "1000.00",
                       "supplier_id": 1, "producer_id": 1, "category_id": 1, "discount": 10,
                       "amount": 5, "description": "Тестовый товар"}
        cls.order = {"order_date": "2026-12-23", "delivery_date": "2026-12-25", "dp_id": 1,
                     "client_id": 7, "status_id": 2, "items": [{"product_id": 1, "amount": 2}]}

    def fails(self, expected, message, *args, **kwargs):
        status, data = call(*args, **kwargs)
        self.assertEqual((status, message in data["detail"]), (expected, True), data)

    # ---------- вход ----------
    def test_01_wrong_password(self):
        self.fails(401, "Неверный логин или пароль", "POST", "/auth/login",
                   body={"login": BOOK["users"][0]["login"], "password": "wrong"})

    def test_02_lock_after_five_failures(self):
        body = {"login": f"nobody-{uuid.uuid4().hex}@example.com", "password": "wrong"}
        for _ in range(5):
            self.fails(401, "Неверный логин", "POST", "/auth/login", body=body)
        self.fails(429, "Слишком много попыток", "POST", "/auth/login", body=body)

    def test_03_expired_and_forged_token(self):
        past = datetime.now(timezone.utc) - timedelta(minutes=1)
        expired = jwt.encode({"sub": "1", "exp": past}, config.JWT_SECRET, algorithm="HS256")
        self.fails(401, "истёк", "GET", "/orders", expired)
        forged = jwt.encode({"sub": "1"}, "x" * 32, algorithm="HS256")
        self.fails(401, "Недействительный токен", "GET", "/orders", forged)

    def test_04_sql_injection_in_login(self):
        self.fails(401, "Неверный логин", "POST", "/auth/login",
                   body={"login": "' OR 1=1 --", "password": "x"})

    # ---------- роли ----------
    def test_05_guest_and_client_only_view(self):
        for token in (None, self.client):
            status, data = call("GET", "/products", token)
            self.assertEqual((status, len(data)), (200, 30))
            self.fails(403, "доступны менеджеру", "GET", query(sort="price_asc"), token)
        self.fails(401, "Требуется вход", "GET", "/orders")
        self.fails(403, "Недостаточно прав", "GET", "/orders", self.client)

    def test_06_manager_views_but_does_not_change(self):
        self.assertEqual(call("GET", "/orders", self.manager)[0], 200)
        self.fails(403, "Недостаточно прав", "POST", "/products", self.manager, self.product)
        self.fails(403, "Недостаточно прав", "DELETE", "/products/1", self.manager)
        self.fails(403, "Недостаточно прав", "POST", "/orders", self.manager, self.order)
        self.fails(403, "Недостаточно прав", "DELETE", "/orders/101", self.manager)

    # ---------- поиск, фильтры, сортировка ----------
    def test_07_search_filter_sort(self):
        _, found = call("GET", query(search="ботинки rieker"), self.manager)
        self.assertEqual(sorted(p["article"] for p in found), ["A456P0", "K567A7", "R654T0"])
        _, found = call("GET", query(supplier_id=1, category_id=2), self.manager)
        self.assertTrue(found and all(p["supplier_id"] == 1 and p["category_id"] == 2 for p in found))
        _, found = call("GET", query(sort="price_desc"), self.manager)
        prices = [float(p["final_price"]) for p in found]
        self.assertEqual(prices, sorted(prices, reverse=True))
        self.assertEqual(call("GET", query(search="%"), self.manager)[1], [])

    # ---------- товары ----------
    def test_08_product_life_cycle(self):
        status, created = call("POST", "/products", self.admin, self.product)
        self.assertEqual(status, 201, created)
        path = f"/products/{created['id']}"
        try:
            self.fails(409, "артикулом уже существует", "POST", "/products", self.admin, self.product)
            self.assertEqual(call("PUT", path, self.admin, {**self.product, "price": "1500.50"})[0], 200)
            _, found = call("GET", query(search="TEST-001"), self.admin)
            self.assertEqual((found[0]["price"], found[0]["final_price"]), (1500.5, 1350.45))
            files = []
            for content in (png(300, 200), jpg(300, 200)):  # второе фото заменяет первое
                status, data = call("POST", path + "/image", self.admin, **upload(content))
                self.assertEqual(status, 200, data)
                files.append(config.UPLOAD_DIR / data["image"])
            self.assertEqual([f.exists() for f in files], [False, True])
            self.fails(400, "справочника", "PUT", path, self.admin, {**self.product, "supplier_id": 999})
        finally:
            self.assertEqual(call("DELETE", path, self.admin)[0], 204)
        self.assertFalse(files[1].exists())
        self.fails(404, "Товар не найден", "DELETE", path, self.admin)

    def test_09_product_in_order_is_protected(self):
        self.fails(409, "есть в заказах", "DELETE", "/products/1", self.admin)

    def test_10_product_validation(self):
        self.fails(422, "Цена", "POST", "/products", self.admin, {**self.product, "price": "-1"})
        self.fails(422, "Скидка", "POST", "/products", self.admin, {**self.product, "discount": 101})
        self.fails(422, "Наименование", "POST", "/products", self.admin, {**self.product, "name": "  "})

    def test_11_image_checks(self):
        self.fails(415, "JPG или PNG", "POST", "/products/1/image", self.admin, **upload(b"MZ not an image"))
        self.fails(413, "3 МБ", "POST", "/products/1/image", self.admin,
                   **upload(b"\xff\xd8\xff" + b"0" * (3 * 1024 * 1024)))
        for content in (png(301, 200), png(300, 201), jpg(301, 200), jpg(300, 201)):
            self.fails(413, "300×200", "POST", "/products/1/image", self.admin, **upload(content))
        for content in (png(0, 0), b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff\xe0"):
            self.fails(415, "повреждено", "POST", "/products/1/image", self.admin, **upload(content))

    # ---------- заказы ----------
    def test_12_order_life_cycle(self):
        status, created = call("POST", "/orders", self.admin, self.order)
        self.assertEqual(status, 201, created)
        number = created["order_number"]
        try:
            changed = {**self.order, "status_id": 3,
                       "items": [{"product_id": 1, "amount": 1}, {"product_id": 7, "amount": 2}]}
            self.assertEqual(call("PUT", f"/orders/{number}", self.admin, changed)[0], 200)
            _, orders = call("GET", "/orders", self.manager)
            order = next(o for o in orders if o["order_number"] == number)
            self.assertEqual((order["status"], len(order["items"]), float(order["total"])),
                             ("Обработка", 2, 5225.0 + 2 * 680.0))
            # ошибка в составе отменяет изменение целиком
            bad = {**changed, "status_id": 1, "items": [{"product_id": 9999, "amount": 1}]}
            self.fails(400, "Проверьте клиента", "PUT", f"/orders/{number}", self.admin, bad)
            _, orders = call("GET", "/orders", self.manager)
            order = next(o for o in orders if o["order_number"] == number)
            self.assertEqual((order["status"], len(order["items"])), ("Обработка", 2))
        finally:
            self.assertEqual(call("DELETE", f"/orders/{number}", self.admin)[0], 204)
        self.fails(404, "Заказ не найден", "DELETE", f"/orders/{number}", self.admin)

    def test_13_order_validation(self):
        self.fails(422, "раньше даты заказа", "POST", "/orders", self.admin,
                   {**self.order, "delivery_date": "2026-12-01"})
        self.fails(422, "Состав заказа", "POST", "/orders", self.admin, {**self.order, "items": []})
        self.fails(422, "дважды", "POST", "/orders", self.admin, {**self.order, "items": self.order["items"] * 2})

    # ---------- перенос данных ----------
    def test_14_import_matches_source(self):
        _, orders = call("GET", "/orders", self.manager)
        imported = {(o["order_number"], i["article"], i["amount"]) for o in orders for i in o["items"]}
        source = {(int(float(r["order_number"])), r["article"], int(float(r.get("amount") or r["amonut"])))
                  for r in BOOK["order_items"]}
        self.assertEqual(source - imported, set())


if __name__ == "__main__":
    unittest.main()
