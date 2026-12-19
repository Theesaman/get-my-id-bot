"""Sozlamalar (.env dan)."""

import os
import re

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
DB_PATH = os.getenv("DB_PATH", "bot.db")
# Admin ID'lari, vergul bilan: ADMINS=123456789,987654321
ADMINS: set[int] = {int(x) for x in re.split(r"[,\s]+", os.getenv("ADMINS", "")) if re.fullmatch(r"\d+", x)}


def is_admin(user_id: int | None) -> bool:
    return user_id is not None and user_id in ADMINS
