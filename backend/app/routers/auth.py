"""Вход в систему."""
from fastapi import APIRouter, HTTPException

from ..database import db_cursor
from ..schemas import LoginIn
from ..security import check_lock, create_token, register_failure, reset_failures, verify_password

router = APIRouter(prefix="/api/auth", tags=["Вход"])


@router.post("/login")
def login(body: LoginIn):
    login_name = body.login.strip().lower()
    check_lock(login_name)

    with db_cursor() as cur:
        cur.execute(
            """SELECT u.id, u.surname, u.name, u.patronymic, u.pass_hash, u.role_id, r.name AS role
               FROM users u JOIN roles r ON r.id = u.role_id
               WHERE u.login = %s""",
            (login_name,),
        )
        user = cur.fetchone()

    if user is None or not verify_password(body.password, user["pass_hash"]):
        register_failure(login_name)
        raise HTTPException(401, "Неверный логин или пароль.")

    reset_failures(login_name)
    parts = (user["surname"], user["name"], user["patronymic"])
    return {
        "token": create_token(user["id"]),
        "role_id": user["role_id"],
        "role": user["role"],
        "full_name": " ".join(p for p in parts if p),
    }
