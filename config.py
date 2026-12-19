"""Sozlamalar (.env yoki hosting panelidagi environment variables dan)."""

import os
import re
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Token: BOT_TOKEN yoki TELEGRAM_BOT_TOKEN (FadeHost va boshqa hostinglar shu nomni ishlatadi)
BOT_TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN")


def _default_db_path() -> str:
    """Hostingda /data papkasi saqlanib qoladi: baza o'sha yerda turadi. Kompyuterda: bot.db."""
    data = Path("/data")
    if data.is_dir() and os.access(data, os.W_OK):
        return str(data / "bot.db")
    return "bot.db"


DB_PATH = os.getenv("DB_PATH") or _default_db_path()
# Admin ID'lari, vergul bilan: ADMINS=123456789,987654321
ADMINS: set[int] = {int(x) for x in re.split(r"[,\s]+", os.getenv("ADMINS", "")) if re.fullmatch(r"\d+", x)}


def is_admin(user_id: int | None) -> bool:
    return user_id is not None and user_id in ADMINS
