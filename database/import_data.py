"""Загрузка данных варианта 2 из user_import.xlsx в базу ShoeStore.

Скрипт читает листы книги, убирает лишние пробелы, хеширует пароли (bcrypt)
и печатает INSERT-скрипт, который выполняет администратор базы.
Запуск:  python import_data.py data/user_import.xlsx > 04_data.sql
"""
import re
import sys
import zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.etree import ElementTree as ET

import bcrypt

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
PHOTOS = Path(__file__).resolve().parent.parent / "backend" / "uploads"


def read_book(path: str) -> dict[str, list[dict]]:
    """Возвращает {лист: [строки в виде словарей]}, ключи берутся из первой строки."""
    book = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in book.namelist():
        for si in ET.fromstring(book.read("xl/sharedStrings.xml")).findall("m:si", NS):
            shared.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
    links = {r.get("Id"): r.get("Target") for r in ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))}

    result = {}
    for sheet in ET.fromstring(book.read("xl/workbook.xml")).find("m:sheets", NS):
        target = links[sheet.get(REL)].lstrip("/")
        xml = ET.fromstring(book.read(target if target.startswith("xl/") else "xl/" + target))
        rows = []
        for row in xml.iter(f"{{{NS['m']}}}row"):
            cells = {}
            for cell in row.findall("m:c", NS):
                value = cell.find("m:v", NS)
                text = value.text if value is not None else "".join(
                    t.text or "" for t in cell.iter(f"{{{NS['m']}}}t"))
                if cell.get("t") == "s" and value is not None:
                    text = shared[int(text)]
                cells[re.match(r"[A-Z]+", cell.get("r")).group()] = (text or "").strip()
            if any(cells.values()):
                rows.append(cells)
        header = {col: name for col, name in rows[0].items() if name}
        result[sheet.get("name").strip()] = [
            {name: r.get(col, "") for col, name in header.items()} for r in rows[1:]]
    return result


def text(value: str) -> str:
    return "NULL" if value == "" else "N'" + value.replace("'", "''") + "'"


def number(value: str) -> str:
    return format(float(value), "g") if "." in value else str(int(value))


def day(value: str) -> str:
    """Дата Excel (число дней) или запись вида 21.12.2026."""
    if re.fullmatch(r"\d+(\.0+)?", value):
        parsed = date(1899, 12, 30) + timedelta(days=int(float(value)))
    else:
        d, m, y = (int(p) for p in value.split("."))
        parsed = date(y, m, d)
    return f"'{parsed:%Y%m%d}'"


def photo(article: str) -> str:
    """Имя файла с фото товара или пустая строка, если фото нет."""
    name = f"{article}.jpg"
    return name if (PHOTOS / name).is_file() else ""


def insert(table: str, columns: list[str], rows: list[list[str]], identity: bool) -> None:
    if identity:
        print(f"SET IDENTITY_INSERT {table} ON;")
    values = ",\n    ".join("(" + ", ".join(r) + ")" for r in rows)
    print(f"INSERT INTO {table} ({', '.join(columns)}) VALUES\n    {values};")
    if identity:
        print(f"SET IDENTITY_INSERT {table} OFF;")
    print("GO")


def main(path: str) -> None:
    book = read_book(path)
    print("USE ShoeStore;\nGO\nSET NOCOUNT ON;\nGO")
    for table, column, identity in [
        ("roles", "name", False), ("category", "name", True), ("producer", "name", True),
        ("supplier", "name", True), ("units", "value", True), ("status", "name", False),
        ("delivery_points", "address", True),
    ]:
        insert(table, ["id", column], [[number(r["id"]), text(r[column])] for r in book[table]], identity)

    insert("users", ["id", "role_id", "surname", "name", "patronymic", "login", "pass_hash"], [
        [number(r["id"]), number(r["role_id"]), text(r["surname"]), text(r["name"]), text(r["patronymic"]),
         text(r["login"].lower()), text(bcrypt.hashpw(r["pass"].encode(), bcrypt.gensalt()).decode())]
        for r in book["users"]], True)

    # фото в исходных данных нет, берётся файл <артикул>.jpg из backend/uploads, если он там есть
    insert("products", ["id", "article", "name", "unit_id", "price", "supplier_id", "producer_id",
                        "category_id", "discount", "amount", "description", "image"], [
        [number(r["id"]), text(r["article"]), text(r["name"]), number(r["unit_id"]), number(r["price"]),
         number(r["supplier_id"]), number(r["producer_id"]), number(r["category_id"]),
         number(r["discount"]), number(r["amount"]), text(r["description"]),
         text(photo(r["article"]))]
        for r in book["products"]], True)

    insert("orders", ["order_number", "order_date", "delivery_date", "dp_id", "client_id", "code", "status_id"], [
        [number(r["order_number"]), day(r["order_date"]), day(r["delivery_date"]), number(r["dp_id"]),
         number(r["client_id"]), number(r["code"]), number(r["status_id"])]
        for r in book["orders"]], True)

    # в исходной таблице состав заказа ссылается на артикул, в базе используется ключ товара
    ids = {r["article"]: number(r["id"]) for r in book["products"]}
    insert("order_items", ["order_number", "product_id", "amount"], [
        [number(r["order_number"]), ids[r["article"]], number(r.get("amount") or r["amonut"])]
        for r in book["order_items"]], False)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1])
