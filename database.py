"""Шар роботи з БД (SQLite через aiosqlite).

Таблиця users зберігає підписників бота і статус платної підписки.
"""
import time
from typing import Optional

import aiosqlite

from config import DB_PATH

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY,
    username      TEXT,
    full_name     TEXT,
    is_paid       INTEGER NOT NULL DEFAULT 0,   -- 0 = безкоштовний, 1 = платний
    paid_until    INTEGER,                       -- unix-час закінчення підписки (NULL = безстроково/немає)
    joined_at     INTEGER NOT NULL,
    is_active     INTEGER NOT NULL DEFAULT 1     -- 0 = заблокував бота
);
"""


async def init_db() -> None:
    """Створити таблиці, якщо їх ще немає."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(_SCHEMA)
        await db.commit()


async def add_user(user_id: int, username: Optional[str], full_name: str) -> None:
    """Додати користувача при /start (або оновити ім'я/активність, якщо вже є)."""
    now = int(time.time())
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO users (user_id, username, full_name, joined_at, is_active)
            VALUES (?, ?, ?, ?, 1)
            ON CONFLICT(user_id) DO UPDATE SET
                username  = excluded.username,
                full_name = excluded.full_name,
                is_active = 1
            """,
            (user_id, username, full_name, now),
        )
        await db.commit()


async def get_user(user_id: int) -> Optional[aiosqlite.Row]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        ) as cur:
            return await cur.fetchone()


async def is_subscribed(user_id: int) -> bool:
    """Чи має користувач активну платну підписку."""
    user = await get_user(user_id)
    if not user or not user["is_paid"]:
        return False
    paid_until = user["paid_until"]
    # NULL → безстрокова підписка; інакше перевіряємо термін
    if paid_until is None:
        return True
    return paid_until > int(time.time())


async def set_paid(user_id: int, days: int = 30) -> None:
    """Активувати платну підписку на N днів (використовується платіжним колбеком)."""
    paid_until = int(time.time()) + days * 86400
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET is_paid = 1, paid_until = ? WHERE user_id = ?",
            (paid_until, user_id),
        )
        await db.commit()


async def set_active(user_id: int, active: bool) -> None:
    """Позначити, чи користувач активний (наприклад, заблокував бота)."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET is_active = ? WHERE user_id = ?",
            (1 if active else 0, user_id),
        )
        await db.commit()


async def get_all_active_ids() -> list[int]:
    """Список id активних користувачів — для розсилки."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT user_id FROM users WHERE is_active = 1"
        ) as cur:
            rows = await cur.fetchall()
            return [r[0] for r in rows]


async def get_stats() -> dict:
    """Статистика для адміна."""
    now = int(time.time())
    async with aiosqlite.connect(DB_PATH) as db:
        async def scalar(query: str, params: tuple = ()) -> int:
            async with db.execute(query, params) as cur:
                row = await cur.fetchone()
                return row[0] if row else 0

        total = await scalar("SELECT COUNT(*) FROM users")
        active = await scalar("SELECT COUNT(*) FROM users WHERE is_active = 1")
        paid = await scalar(
            """
            SELECT COUNT(*) FROM users
            WHERE is_paid = 1 AND (paid_until IS NULL OR paid_until > ?)
            """,
            (now,),
        )
    return {"total": total, "active": active, "paid": paid}
