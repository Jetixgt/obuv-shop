# Магазин ООО «Обувь»

Веб-приложение для просмотра товаров и работы с заказами. Учебная практика УП.04, вариант 2.

**Стек:** SQL Server 2022, Python 3.13, FastAPI, React 19, Vite.

## Возможности

| Роль | Что доступно |
| --- | --- |
| Гость и клиент | просмотр товаров |
| Менеджер | товары с поиском, фильтрами и сортировкой, просмотр заказов |
| Администратор | всё перечисленное, а также добавление, изменение и удаление товаров и заказов |

## Структура

- `database` — создание таблиц, права доступа, резервная копия, загрузка исходных данных
- `backend` — API на FastAPI и автотесты
- `frontend` — интерфейс на React

## Установка

1. Выполнить `database/01_schema.sql` на SQL Server с включённым TCP (порт 1433).
2. Выполнить `database/02_security.sql`, передав пароль для логина `obuv_app` в параметре `AppPassword`.
3. Скопировать `backend/.env.example` в `backend/.env`, указать этот пароль и случайную строку `JWT_SECRET`.
4. Установить зависимости бэкенда:
   ```
   cd backend
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```
5. Положить файл задания в `database/data/user_import.xlsx`, получить и выполнить скрипт с данными:
   ```
   cd database
   ..\backend\.venv\Scripts\python import_data.py data\user_import.xlsx > 04_data.sql
   ```
6. Установить зависимости интерфейса: `npm ci` в папке `frontend`.

## Запуск

Файл `start.bat` запускает обе части. Вручную:

```
cd backend   и   .venv\Scripts\python -m app.main
cd frontend  и   npm run dev
```

Интерфейс: http://localhost:5173, описание API: http://127.0.0.1:8000/docs

## Проверка

При запущенном бэкенде: `cd backend`, затем `.venv\Scripts\python -m unittest tests.test_api -v`

## Фото товаров

Четыре фото лежат в `backend/uploads` и названы по артикулу товара, `import_data.py` подставляет их сам. Все уменьшены до 300×200.

| Файл | Автор и источник | Лицензия |
| --- | --- | --- |
| `H341F7.jpg` | [rawpixel](https://www.rawpixel.com/image/3284270/free-photo-image-shoe-man-apparel-beauty) | CC0 |
| `K671N4.jpg` | Mizael Contreras, [Викисклад](https://commons.wikimedia.org/wiki/File:Converse_Jack_Purcell_sneakers_on_white_canvas.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.ru) |
| `B789R3.jpg` | Kristin Hardwick, [StockSnap](https://stocksnap.io/photo/sneakers-shoes-U20YIXFQBC) | CC0 |
| `C234T6.jpg` | Oliver1983, [Викисклад](https://commons.wikimedia.org/wiki/File:Herrenschuh091.jpg) | общественное достояние |

## Защита данных

- пароли хранятся в виде хешей bcrypt;
- приложение подключается под логином с минимальными правами, без доступа к структуре базы;
- все значения передаются в запросы параметрами;
- права роли проверяет сервер, роль читается из базы при каждом запросе;
- после пяти неудачных попыток вход блокируется на минуту;
- секреты и исходный файл с паролями исключены из репозитория.
