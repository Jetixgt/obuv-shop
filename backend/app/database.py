"""Подключение к SQL Server."""
from contextlib import contextmanager

import pymssql

from . import config


@contextmanager
def db_cursor():
    """Курсор в транзакции: при успехе commit, при любой ошибке rollback."""
    conn = pymssql.connect(
        server=config.DB_SERVER,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
        login_timeout=5,
        charset="UTF-8",
    )
    try:
        yield conn.cursor(as_dict=True)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
