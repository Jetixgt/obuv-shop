"""Проверка паролей, токены и ролевой доступ."""
import time
from datetime import datetime, timedelta, timezone
from enum import IntEnum

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import config
from .database import db_cursor

ALGORITHM = "HS256"
MAX_ATTEMPTS = 5          # неудачных попыток входа подряд
LOCK_SECONDS = 60         # на сколько блокируется логин

bearer = HTTPBearer(auto_error=False)
_failures: dict[str, tuple[int, float]] = {}


class Role(IntEnum):
    ADMIN = 1
    MANAGER = 2
    CLIENT = 3


def verify_password(password: str, pass_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), pass_hash.encode("ascii"))
    except ValueError:
        return False


def check_lock(login: str) -> None:
    count, last = _failures.get(login, (0, 0.0))
    if count >= MAX_ATTEMPTS:
        wait = int(LOCK_SECONDS - (time.monotonic() - last))
        if wait > 0:
            raise HTTPException(429, f"Слишком много попыток входа. Повторите через {wait} с.")
        _failures.pop(login, None)


def register_failure(login: str) -> None:
    count, _ = _failures.get(login, (0, 0.0))
    _failures[login] = (count + 1, time.monotonic())


def reset_failures(login: str) -> None:
    _failures.pop(login, None)


def create_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=config.JWT_MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": expires}, config.JWT_SECRET, algorithm=ALGORITHM)


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict | None:
    """Пользователь по токену. Без токена возвращается None: это гость."""
    if credentials is None:
        return None
    try:
        payload = jwt.decode(credentials.credentials, config.JWT_SECRET, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Срок действия сессии истёк. Войдите заново.")
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(401, "Недействительный токен. Войдите заново.")

    with db_cursor() as cur:
        # роль берётся из базы, а не из токена: смена роли действует сразу
        cur.execute(
            "SELECT id, role_id, surname, name, patronymic FROM users WHERE id = %s", (user_id,)
        )
        user = cur.fetchone()
    if user is None:
        raise HTTPException(401, "Пользователь не найден. Войдите заново.")
    return user


def require_role(*roles: Role):
    """Зависимость FastAPI: пропускает только перечисленные роли."""

    def checker(user: dict | None = Depends(current_user)) -> dict:
        if user is None:
            raise HTTPException(401, "Требуется вход в систему.")
        if user["role_id"] not in roles:
            raise HTTPException(403, "Недостаточно прав для этого действия.")
        return user

    return checker
