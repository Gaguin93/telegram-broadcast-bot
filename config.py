"""Конфігурація бота — читаємо з .env."""
import os

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DB_PATH = os.getenv("DB_PATH", "bot.db")

# ADMIN_ID може містити кілька id через кому: "111,222,333"
_raw_admins = os.getenv("ADMIN_ID", "")
ADMIN_IDS = {
    int(x.strip()) for x in _raw_admins.split(",") if x.strip().isdigit()
}

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN не заданий. Скопіюйте .env.example → .env і заповніть.")

if not ADMIN_IDS:
    raise RuntimeError("ADMIN_ID не заданий у .env")


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS
