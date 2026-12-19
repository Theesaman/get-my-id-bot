"""SQLite baza: foydalanuvchilar, majburiy kanallar va sozlamalar."""

import json
import sqlite3
import time
from pathlib import Path

DAY = 86400
_conn: sqlite3.Connection | None = None


def connect(path: str | Path = "bot.db") -> None:
    global _conn
    _conn = sqlite3.connect(path, check_same_thread=False)
    _conn.row_factory = sqlite3.Row
    _conn.executescript(
        """
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS users (
            id         INTEGER PRIMARY KEY,
            first_name TEXT,
            username   TEXT,
            tg_lang    TEXT,          -- Telegram tili
            lang       TEXT,          -- /lang bilan tanlangan til
            joined_at  INTEGER NOT NULL,
            last_seen  INTEGER NOT NULL,
            blocked    INTEGER NOT NULL DEFAULT 0,   -- botni bloklagan
            banned     INTEGER NOT NULL DEFAULT 0    -- admin bloklagan
        );
        CREATE TABLE IF NOT EXISTS channels (
            chat_id TEXT PRIMARY KEY,   -- "@username" yoki "-100..."
            url     TEXT NOT NULL,
            title   TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
        """
    )
    _conn.commit()


def db() -> sqlite3.Connection:
    assert _conn is not None, "db.connect() chaqirilmagan"
    return _conn


# ---------------------------------------------------------------- foydalanuvchilar


def touch_user(user_id: int, first_name: str | None, username: str | None, tg_lang: str | None) -> None:
    now = int(time.time())
    db().execute(
        """INSERT INTO users (id, first_name, username, tg_lang, joined_at, last_seen)
           VALUES (?, ?, ?, ?, ?, ?)
           ON CONFLICT(id) DO UPDATE SET first_name=excluded.first_name, username=excluded.username,
               tg_lang=excluded.tg_lang, last_seen=excluded.last_seen, blocked=0""",
        (user_id, first_name, username, tg_lang, now, now),
    )
    db().commit()


def get_user(user_id: int) -> sqlite3.Row | None:
    return db().execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()


def set_lang(user_id: int, lang: str) -> None:
    now = int(time.time())
    db().execute(
        """INSERT INTO users (id, lang, joined_at, last_seen) VALUES (?, ?, ?, ?)
           ON CONFLICT(id) DO UPDATE SET lang=excluded.lang""",
        (user_id, lang, now, now),
    )
    db().commit()


def get_saved_lang(user_id: int) -> str | None:
    row = db().execute("SELECT lang FROM users WHERE id=?", (user_id,)).fetchone()
    return row["lang"] if row else None


def set_blocked(user_id: int, blocked: bool) -> None:
    db().execute("UPDATE users SET blocked=? WHERE id=?", (int(blocked), user_id))
    db().commit()


def set_banned(user_id: int, banned: bool) -> bool:
    cur = db().execute("UPDATE users SET banned=? WHERE id=?", (int(banned), user_id))
    db().commit()
    return cur.rowcount > 0


def is_banned(user_id: int) -> bool:
    row = db().execute("SELECT banned FROM users WHERE id=?", (user_id,)).fetchone()
    return bool(row and row["banned"])


def broadcast_ids() -> list[int]:
    return [r["id"] for r in db().execute("SELECT id FROM users WHERE blocked=0 AND banned=0 ORDER BY id")]


def all_users() -> list[sqlite3.Row]:
    return db().execute("SELECT * FROM users ORDER BY joined_at").fetchall()


def stats() -> dict:
    now = int(time.time())
    q = lambda sql, *a: db().execute(sql, a).fetchone()[0]  # noqa: E731
    langs = db().execute(
        "SELECT COALESCE(lang, tg_lang, '?') AS l, COUNT(*) AS n FROM users GROUP BY l ORDER BY n DESC"
    ).fetchall()
    return {
        "total": q("SELECT COUNT(*) FROM users"),
        "active": q("SELECT COUNT(*) FROM users WHERE blocked=0 AND banned=0"),
        "blocked": q("SELECT COUNT(*) FROM users WHERE blocked=1"),
        "banned": q("SELECT COUNT(*) FROM users WHERE banned=1"),
        "new_today": q("SELECT COUNT(*) FROM users WHERE joined_at>=?", now - DAY),
        "new_week": q("SELECT COUNT(*) FROM users WHERE joined_at>=?", now - 7 * DAY),
        "new_month": q("SELECT COUNT(*) FROM users WHERE joined_at>=?", now - 30 * DAY),
        "online_today": q("SELECT COUNT(*) FROM users WHERE last_seen>=?", now - DAY),
        "langs": [(r["l"], r["n"]) for r in langs],
    }


# ---------------------------------------------------------------- kanallar


def list_channels() -> list[sqlite3.Row]:
    return db().execute("SELECT * FROM channels ORDER BY rowid").fetchall()


def add_channel(chat_id: str, url: str, title: str) -> None:
    db().execute(
        "INSERT INTO channels VALUES (?, ?, ?) ON CONFLICT(chat_id) DO UPDATE SET url=excluded.url, title=excluded.title",
        (chat_id, url, title),
    )
    db().commit()


def remove_channel(chat_id: str) -> None:
    db().execute("DELETE FROM channels WHERE chat_id=?", (chat_id,))
    db().commit()


# ---------------------------------------------------------------- sozlamalar


def get_setting(key: str, default: str | None = None) -> str | None:
    row = db().execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(key: str, value: str) -> None:
    db().execute("INSERT INTO settings VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
    db().commit()


def import_legacy_langs(path: Path) -> int:
    """Eski users.json (id -> til) faylini bazaga ko'chiradi, bir marta."""
    if get_setting("legacy_imported") or not path.exists():
        return 0
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        data = {}
    for uid, lang in data.items():
        set_lang(int(uid), lang)
    set_setting("legacy_imported", "1")
    return len(data)
