"""Majburiy obuna: xizmatdan foydalanishdan oldin kanallarga obunani tekshiradi.

.env da:
    CHANNELS=@kanal1,@kanal2
Yopiq kanal uchun ID va taklif havolasini "|" bilan yozing:
    CHANNELS=@kanal1,-1001234567890|https://t.me/+AbCdEf
Bot har bir kanalda ADMIN bo'lishi shart, aks holda obunani tekshira olmaydi.

CHANNELS faqat birinchi ishga tushishda bazaga yoziladi. Keyin kanallar
admin paneldan (/admin -> Majburiy kanallar) boshqariladi.
"""

import logging
import os
import re
import time
from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware, Bot
from aiogram.dispatcher.flags import get_flag
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, TelegramObject

import db
from config import is_admin

log = logging.getLogger(__name__)

OK_STATUSES = {ChatMemberStatus.CREATOR, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.MEMBER}
CACHE_SECONDS = 60  # obuna bo'lgan foydalanuvchini qayta tekshirmaslik vaqti


@dataclass
class Channel:
    chat_id: int | str
    url: str
    title: str


CHANNELS: list[Channel] = []
_ok_cache: dict[int, float] = {}
# foydalanuvchi obuna bo'lgach bajariladigan, kutib turgan amal: user_id -> (handler, event, data)
PENDING: dict[int, tuple[Callable, Message, dict]] = {}


_LINK = re.compile(r"^(?:https?://)?(?:www\.)?(?:t|telegram)\.me/([A-Za-z0-9_]{4,})/?$")
_USERNAME = re.compile(r"^@?([A-Za-z][A-Za-z0-9_]{3,})$")


def parse_channels(raw: str) -> list[Channel]:
    """Qabul qilinadi: @kanal, kanal, https://t.me/kanal, t.me/kanal, -100123|https://t.me/+abc"""
    result = []
    for i, item in enumerate(p.strip() for p in raw.split(",") if p.strip()):
        ref, _, url = item.partition("|")
        ref, url = ref.strip(), url.strip()
        m = _LINK.match(ref) or _USERNAME.match(ref)
        if m:
            username = m.group(1)
            chat_id: int | str = f"@{username}"
            url = url or f"https://t.me/{username}"
        elif re.fullmatch(r"-?\d+", ref):
            chat_id = int(ref)
            if not url:
                raise SystemExit(f"CHANNELS: {ref} uchun taklif havolasi kerak: {ref}|https://t.me/+...")
        elif "/+" in ref or "joinchat" in ref:
            raise SystemExit(
                f"CHANNELS: yopiq kanal havolasi ({ref}) bilan obunani tekshirib bo'lmaydi.\n"
                f"Kanal ID'sini yozing: -1001234567890|{ref}"
            )
        else:
            raise SystemExit(f"CHANNELS: '{ref}' tushunarsiz. Masalan: @kanal yoki https://t.me/kanal")
        result.append(Channel(chat_id=chat_id, url=url, title=f"Kanal {i + 1}"))
    return result


async def load_channels(bot: Bot) -> None:
    """Birinchi marta .env dagi CHANNELS ni bazaga yozadi, keyin bazadan o'qiydi."""
    if not db.get_setting("channels_seeded"):
        for ch in parse_channels(os.getenv("CHANNELS", "")):
            title = ch.title
            try:
                title = (await bot.get_chat(ch.chat_id)).title or title
            except Exception as e:
                log.warning("Kanal topilmadi yoki bot admin emas: %s (%s)", ch.chat_id, e)
            db.add_channel(str(ch.chat_id), ch.url, title)
        db.set_setting("channels_seeded", "1")
    reload_channels()
    log.info("Majburiy kanallar: %s", [c.chat_id for c in CHANNELS] or "yo'q")


def reload_channels() -> None:
    """Kanallar ro'yxatini bazadan qayta o'qiydi (admin o'zgartirgandan keyin)."""
    CHANNELS[:] = [
        Channel(
            chat_id=int(r["chat_id"]) if re.fullmatch(r"-?\d+", r["chat_id"]) else r["chat_id"],
            url=r["url"],
            title=r["title"],
        )
        for r in db.list_channels()
    ]
    _ok_cache.clear()


async def missing_channels(bot: Bot, user_id: int) -> list[Channel]:
    """Foydalanuvchi obuna bo'lmagan kanallar ro'yxati (bo'sh = hammasiga obuna)."""
    if not CHANNELS or is_admin(user_id):
        return []
    if time.monotonic() - _ok_cache.get(user_id, -1e9) < CACHE_SECONDS:
        return []
    missing = []
    for ch in CHANNELS:
        try:
            member = await bot.get_chat_member(ch.chat_id, user_id)
        except Exception as e:  # bot admin emas: foydalanuvchini to'smaymiz
            log.warning("Obunani tekshirib bo'lmadi %s: %s", ch.chat_id, e)
            continue
        ok = member.status in OK_STATUSES or (
            member.status == ChatMemberStatus.RESTRICTED and getattr(member, "is_member", False)
        )
        if not ok:
            missing.append(ch)
    if not missing:
        _ok_cache[user_id] = time.monotonic()
    else:
        _ok_cache.pop(user_id, None)
    return missing


def sub_keyboard(channels: list[Channel], check_text: str) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=f"➕ {c.title}", url=c.url)] for c in channels]
    rows.append([InlineKeyboardButton(text=check_text, callback_data="subcheck")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


class SubscriptionMiddleware(BaseMiddleware):
    """flags={"sub": True} bilan belgilangan handlerlarni obunasiz ishlatmaydi."""

    def __init__(self, prompt: Callable[[Message, list[Channel]], Awaitable[Any]]):
        self.prompt = prompt

    async def __call__(self, handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        if not get_flag(data, "sub") or not isinstance(event, Message):
            return await handler(event, data)
        if event.chat.type != ChatType.PRIVATE or event.from_user is None:
            return await handler(event, data)
        missing = await missing_channels(data["bot"], event.from_user.id)
        if not missing:
            return await handler(event, data)
        # obunadan keyin avtomatik bajarish uchun amalni saqlab qo'yamiz
        PENDING[event.from_user.id] = (handler, event, data)
        await self.prompt(event, missing)
