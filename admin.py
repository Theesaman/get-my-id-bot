"""Admin panel: /admin

- 📊 Statistika
- 📨 Reklama yuborish (har qanday xabar, tugmalar bilan yoki forward ko'rinishida)
- 📢 Majburiy kanallarni qo'shish / o'chirish
- 👤 Foydalanuvchini topish, ban / unban
- 📥 Foydalanuvchilar ro'yxati (CSV)
"""

import asyncio
import csv
import io
import logging
import re
import time
from datetime import datetime
from html import escape

from aiogram import Bot, F, Router
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    MessageOriginChannel,
    MessageOriginUser,
)

import db
from config import ADMINS, is_admin
from subscription import parse_channels, reload_channels

log = logging.getLogger(__name__)
router = Router(name="admin")
router.message.filter(F.chat.type == ChatType.PRIVATE, F.from_user.id.func(is_admin))
router.callback_query.filter(F.from_user.id.func(is_admin))

SEND_DELAY = 0.04  # ~25 xabar/soniya, Telegram limiti 30


class Broadcast(StatesGroup):
    message = State()
    buttons = State()


class AddChannel(StatesGroup):
    waiting = State()


class FindUser(StatesGroup):
    waiting = State()


def kb(*rows: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    """kb([("Matn", "callback")], ...) — url uchun callback o'rniga "url:https://..." yozing."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=text, url=data[4:]) if data.startswith("url:")
                else InlineKeyboardButton(text=text, callback_data=data)
                for text, data in row
            ]
            for row in rows
        ]
    )


BACK = [("⬅️ Orqaga", "adm:home")]
CANCEL = [("❌ Bekor qilish", "adm:cancel")]


def home_kb() -> InlineKeyboardMarkup:
    return kb(
        [("📊 Statistika", "adm:stats")],
        [("📨 Reklama yuborish", "adm:bc")],
        [("📢 Majburiy kanallar", "adm:ch"), ("👤 Foydalanuvchi", "adm:user")],
        [("📥 Foydalanuvchilar (CSV)", "adm:export")],
    )


HOME_TEXT = "🛠 <b>Admin panel</b>\n\nKerakli bo'limni tanlang:"


def fmt_time(ts: int | None) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M") if ts else "—"


async def edit_or_send(call: CallbackQuery, text: str, markup: InlineKeyboardMarkup | None = None) -> None:
    try:
        await call.message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest:
        await call.message.answer(text, reply_markup=markup)


# ---------------------------------------------------------------- bosh menyu


@router.message(Command("admin", "panel"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(HOME_TEXT, reply_markup=home_kb())


@router.message(Command("cancel"), StateFilter("*"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("❌ Bekor qilindi.", reply_markup=home_kb())


@router.callback_query(F.data == "adm:home")
async def cb_home(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await edit_or_send(call, HOME_TEXT, home_kb())
    await call.answer()


@router.callback_query(F.data == "adm:cancel")
async def cb_cancel(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await edit_or_send(call, "❌ Bekor qilindi.\n\n" + HOME_TEXT, home_kb())
    await call.answer()


# ---------------------------------------------------------------- statistika


@router.callback_query(F.data == "adm:stats")
async def cb_stats(call: CallbackQuery) -> None:
    s = db.stats()
    langs = "\n".join(f"   • {escape(str(lang))}: {n}" for lang, n in s["langs"]) or "   —"
    text = (
        "📊 <b>Statistika</b>\n\n"
        f"👥 Jami foydalanuvchilar: <b>{s['total']}</b>\n"
        f"✅ Faol (reklama boradi): <b>{s['active']}</b>\n"
        f"🚫 Botni bloklaganlar: <b>{s['blocked']}</b>\n"
        f"⛔ Admin bloklaganlar: <b>{s['banned']}</b>\n\n"
        f"🆕 Bugun qo'shilgan: <b>{s['new_today']}</b>\n"
        f"📅 7 kunda: <b>{s['new_week']}</b>\n"
        f"🗓 30 kunda: <b>{s['new_month']}</b>\n"
        f"🔥 So'nggi 24 soatda faol: <b>{s['online_today']}</b>\n\n"
        f"🌐 Tillar:\n{langs}\n\n"
        f"🕒 {datetime.now():%Y-%m-%d %H:%M:%S}"
    )
    await edit_or_send(call, text, kb([("🔄 Yangilash", "adm:stats")], BACK))
    await call.answer()


# ---------------------------------------------------------------- reklama

_bc_task: asyncio.Task | None = None
_bc_stop = asyncio.Event()


def parse_buttons(text: str) -> InlineKeyboardMarkup | None:
    """Har qator bitta qator tugma. Bir qatorda bir nechta tugma: " | " bilan.
    Format:  Matn - https://havola
    """
    rows = []
    for raw_line in text.strip().splitlines():
        row = []
        for part in raw_line.split("|"):
            m = re.match(r"^\s*(.+?)\s+-\s+(https?://\S+|tg://\S+)\s*$", part)
            if not m:
                return None
            row.append(InlineKeyboardButton(text=m.group(1), url=m.group(2)))
        if row:
            rows.append(row)
    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None


def markup_to_data(markup: InlineKeyboardMarkup | None) -> list | None:
    return [[(b.text, b.url) for b in row] for row in markup.inline_keyboard] if markup else None


def data_to_markup(data: list | None) -> InlineKeyboardMarkup | None:
    if not data:
        return None
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t, url=u) for t, u in row] for row in data]
    )


@router.callback_query(F.data == "adm:bc")
async def cb_broadcast(call: CallbackQuery, state: FSMContext) -> None:
    if _bc_task and not _bc_task.done():
        await call.answer("⏳ Oldingi reklama hali yuborilmoqda.", show_alert=True)
        return
    await state.set_state(Broadcast.message)
    await edit_or_send(
        call,
        "📨 <b>Reklama</b>\n\n"
        "Foydalanuvchilarga yuboriladigan xabarni menga yuboring: matn, rasm, video, "
        "fayl, ovozli xabar, albomdan bitta rasm yoki boshqa kanaldan forward.\n\n"
        f"Hozir reklama boradigan foydalanuvchilar: <b>{len(db.broadcast_ids())}</b>",
        kb(CANCEL),
    )
    await call.answer()


@router.message(Broadcast.message)
async def bc_got_message(message: Message, state: FSMContext, bot: Bot) -> None:
    await state.update_data(src_chat=message.chat.id, src_msg=message.message_id, buttons=None)
    await show_bc_preview(message.chat.id, state, bot)


async def show_bc_preview(chat_id: int, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    await bot.send_message(chat_id, "👀 <b>Ko'rinishi:</b>")
    await bot.copy_message(chat_id, data["src_chat"], data["src_msg"], reply_markup=data_to_markup(data["buttons"]))
    n = len(db.broadcast_ids())
    await bot.send_message(
        chat_id,
        f"Xabar <b>{n}</b> ta foydalanuvchiga yuboriladi. Tasdiqlaysizmi?",
        reply_markup=kb(
            [("✅ Yuborish", "adm:bcgo:copy")],
            [("🔗 Tugma qo'shish", "adm:bcbtn"), ("↪️ Forward qilib yuborish", "adm:bcgo:fwd")],
            CANCEL,
        ),
    )


@router.callback_query(F.data == "adm:bcbtn", Broadcast.message)
async def cb_bc_buttons(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Broadcast.buttons)
    await edit_or_send(
        call,
        "🔗 <b>Tugmalarni yuboring</b>\n\n"
        "Har bir qator — bitta qator tugma. Bir qatorga bir nechta tugma: <code>|</code> bilan.\n\n"
        "<b>Namuna:</b>\n"
        "<code>Kanalga o'tish - https://t.me/kanal\n"
        "Sayt - https://example.com | Admin - https://t.me/admin</code>",
        kb(CANCEL),
    )
    await call.answer()


@router.message(Broadcast.buttons)
async def bc_got_buttons(message: Message, state: FSMContext, bot: Bot) -> None:
    markup = parse_buttons(message.text or "")
    if not markup:
        await message.answer("⚠️ Format noto'g'ri. Namuna: <code>Kanal - https://t.me/kanal</code>", reply_markup=kb(CANCEL))
        return
    await state.update_data(buttons=markup_to_data(markup))
    await state.set_state(Broadcast.message)
    await show_bc_preview(message.chat.id, state, bot)


@router.callback_query(F.data.startswith("adm:bcgo:"), StateFilter(Broadcast.message, Broadcast.buttons))
async def cb_bc_go(call: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    global _bc_task
    if _bc_task and not _bc_task.done():
        await call.answer("⏳ Oldingi reklama hali yuborilmoqda.", show_alert=True)
        return
    data = await state.get_data()
    await state.clear()
    mode = call.data.split(":")[-1]
    await call.message.edit_text("🚀 Yuborish boshlandi...", reply_markup=kb([("⛔ To'xtatish", "adm:bcstop")]))
    _bc_stop.clear()
    _bc_task = asyncio.create_task(
        safe_broadcast(
            bot, data["src_chat"], data["src_msg"], data_to_markup(data["buttons"]), mode == "fwd",
            call.message.chat.id, call.message.message_id,
        )
    )
    await call.answer()


@router.callback_query(F.data == "adm:bcstop")
async def cb_bc_stop(call: CallbackQuery) -> None:
    _bc_stop.set()
    await call.answer("⛔ To'xtatilmoqda...")


async def send_one(bot: Bot, user_id: int, src_chat: int, src_msg: int, markup, forward: bool) -> str:
    """Natija: ok | blocked | failed"""
    for _ in range(3):
        try:
            if forward:
                await bot.forward_message(user_id, src_chat, src_msg)
            else:
                await bot.copy_message(user_id, src_chat, src_msg, reply_markup=markup)
            return "ok"
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except TelegramForbiddenError:
            db.set_blocked(user_id, True)
            return "blocked"
        except TelegramBadRequest as e:
            if "chat not found" in str(e).lower() or "user is deactivated" in str(e).lower():
                db.set_blocked(user_id, True)
                return "blocked"
            return "failed"
        except Exception as e:  # tarmoq xatosi va h.k.
            log.warning("Reklama %s ga yuborilmadi: %s", user_id, e)
            return "failed"
    return "failed"


async def safe_broadcast(bot: Bot, *args) -> None:
    try:
        await run_broadcast(bot, *args)
    except Exception:
        log.exception("Reklama yuborishda xato")
        await bot.send_message(args[4], "⚠️ Reklama yuborishda kutilmagan xato yuz berdi. Logni tekshiring.")


async def run_broadcast(
    bot: Bot, src_chat: int, src_msg: int, markup, forward: bool, admin_chat: int, progress_id: int
) -> None:
    ids = db.broadcast_ids()
    total = len(ids)
    counts = {"ok": 0, "blocked": 0, "failed": 0}
    started = time.monotonic()
    last_edit = 0.0
    stop_kb = kb([("⛔ To'xtatish", "adm:bcstop")])

    def report(done: int, title: str) -> str:
        return (
            f"{title}\n\n"
            f"📤 Jarayon: <b>{done}/{total}</b>\n"
            f"✅ Yetkazildi: <b>{counts['ok']}</b>\n"
            f"🚫 Bloklagan: <b>{counts['blocked']}</b>\n"
            f"⚠️ Xato: <b>{counts['failed']}</b>\n"
            f"⏱ Vaqt: {int(time.monotonic() - started)} s"
        )

    done = 0
    for uid in ids:
        if _bc_stop.is_set():
            break
        counts[await send_one(bot, uid, src_chat, src_msg, markup, forward)] += 1
        done += 1
        if time.monotonic() - last_edit > 3:
            last_edit = time.monotonic()
            try:
                await bot.edit_message_text(
                    report(done, "🚀 <b>Yuborilmoqda...</b>"), chat_id=admin_chat, message_id=progress_id, reply_markup=stop_kb
                )
            except TelegramBadRequest:
                pass
        await asyncio.sleep(SEND_DELAY)

    title = "⛔ <b>Reklama to'xtatildi</b>" if _bc_stop.is_set() else "✅ <b>Reklama yakunlandi</b>"
    try:
        await bot.edit_message_text(report(done, title), chat_id=admin_chat, message_id=progress_id, reply_markup=kb(BACK))
    except TelegramBadRequest:
        await bot.send_message(admin_chat, report(done, title), reply_markup=kb(BACK))


# ---------------------------------------------------------------- majburiy kanallar


def channels_view() -> tuple[str, InlineKeyboardMarkup]:
    chans = db.list_channels()
    if chans:
        body = "\n".join(
            f"{i}. <a href=\"{escape(c['url'])}\">{escape(c['title'])}</a> — <code>{escape(c['chat_id'])}</code>"
            for i, c in enumerate(chans, 1)
        )
    else:
        body = "Hozircha kanal yo'q — majburiy obuna o'chiq."
    rows = [[(f"❌ {c['title'][:30]}", f"adm:chdel:{c['chat_id']}")] for c in chans]
    rows.append([("➕ Kanal qo'shish", "adm:chadd")])
    rows.append(BACK)
    return f"📢 <b>Majburiy kanallar</b>\n\n{body}\n\nO'chirish uchun kanal tugmasini bosing.", kb(*rows)


@router.callback_query(F.data == "adm:ch")
async def cb_channels(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    text, markup = channels_view()
    await edit_or_send(call, text, markup)
    await call.answer()


@router.callback_query(F.data.startswith("adm:chdel:"))
async def cb_channel_del(call: CallbackQuery) -> None:
    chat_id = call.data.removeprefix("adm:chdel:")
    await edit_or_send(
        call,
        f"🗑 <code>{escape(chat_id)}</code> majburiy kanallardan o'chirilsinmi?",
        kb([("✅ Ha, o'chirish", f"adm:chrm:{chat_id}"), ("⬅️ Yo'q", "adm:ch")]),
    )
    await call.answer()


@router.callback_query(F.data.startswith("adm:chrm:"))
async def cb_channel_rm(call: CallbackQuery) -> None:
    db.remove_channel(call.data.removeprefix("adm:chrm:"))
    reload_channels()
    text, markup = channels_view()
    await edit_or_send(call, "✅ O'chirildi.\n\n" + text, markup)
    await call.answer()


@router.callback_query(F.data == "adm:chadd")
async def cb_channel_add(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AddChannel.waiting)
    await edit_or_send(
        call,
        "➕ <b>Kanal qo'shish</b>\n\n"
        "1. Avval botni kanalga <b>admin</b> qiling.\n"
        "2. Keyin menga quyidagilardan birini yuboring:\n"
        "   • kanal username: <code>@kanal</code>\n"
        "   • havola: <code>https://t.me/kanal</code>\n"
        "   • kanaldan istalgan postni <b>forward</b> qiling (yopiq kanal uchun eng oson yo'l)\n"
        "   • yoki <code>-1001234567890|https://t.me/+havola</code>",
        kb(CANCEL),
    )
    await call.answer()


@router.message(AddChannel.waiting)
async def channel_got(message: Message, state: FSMContext, bot: Bot) -> None:
    given_url = ""
    if isinstance(message.forward_origin, MessageOriginChannel):
        chat_ref: int | str = message.forward_origin.chat.id
    else:
        try:
            parsed = parse_channels((message.text or "").strip())
        except SystemExit as e:
            await message.answer(f"⚠️ {escape(str(e))}", reply_markup=kb(CANCEL))
            return
        if len(parsed) != 1:
            await message.answer("⚠️ Bitta kanal yuboring.", reply_markup=kb(CANCEL))
            return
        chat_ref, given_url = parsed[0].chat_id, parsed[0].url

    try:
        chat = await bot.get_chat(chat_ref)
    except TelegramBadRequest:
        await message.answer("⚠️ Kanal topilmadi. Bot kanalga qo'shilganini tekshiring.", reply_markup=kb(CANCEL))
        return
    try:
        me = await bot.me()
        member = await bot.get_chat_member(chat.id, me.id)
        is_bot_admin = member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.CREATOR)
    except TelegramBadRequest:
        is_bot_admin = False
    if not is_bot_admin:
        await message.answer(
            f"⚠️ Bot <b>{escape(chat.title or str(chat.id))}</b> kanalida admin emas.\n"
            "Botni admin qiling va qaytadan yuboring.",
            reply_markup=kb(CANCEL),
        )
        return

    if chat.username:
        chat_id, url = f"@{chat.username}", f"https://t.me/{chat.username}"
    else:
        chat_id = str(chat.id)
        url = given_url if "t.me/+" in given_url or "joinchat" in given_url else (chat.invite_link or "")
        if not url:
            try:
                url = (await bot.create_chat_invite_link(chat.id, name="Majburiy obuna")).invite_link
            except TelegramBadRequest:
                await message.answer(
                    "⚠️ Taklif havolasini yarata olmadim. Botga \"Foydalanuvchilarni taklif qilish\" "
                    "huquqini bering yoki <code>ID|https://t.me/+havola</code> ko'rinishida yuboring.",
                    reply_markup=kb(CANCEL),
                )
                return

    db.add_channel(chat_id, url, chat.title or chat_id)
    reload_channels()
    await state.clear()
    text, markup = channels_view()
    await message.answer(f"✅ <b>{escape(chat.title or chat_id)}</b> qo'shildi.\n\n" + text, reply_markup=markup)


# ---------------------------------------------------------------- foydalanuvchi


def user_view(uid: int) -> tuple[str, InlineKeyboardMarkup]:
    u = db.get_user(uid)
    if not u:
        return f"⚠️ <code>{uid}</code> bazada yo'q (botdan foydalanmagan).", kb([("🔎 Boshqa ID", "adm:user")], BACK)
    name = escape(u["first_name"] or "—")
    uname = f"@{escape(u['username'])}" if u["username"] else "—"
    text = (
        "👤 <b>Foydalanuvchi</b>\n\n"
        f"ID: <code>{u['id']}</code>\n"
        f"Ism: <a href=\"tg://user?id={u['id']}\">{name}</a>\n"
        f"Username: {uname}\n"
        f"Til: {escape(u['lang'] or u['tg_lang'] or '—')}\n"
        f"Qo'shilgan: {fmt_time(u['joined_at'])}\n"
        f"Oxirgi faollik: {fmt_time(u['last_seen'])}\n"
        f"Botni bloklagan: {'ha' if u['blocked'] else 'yo‘q'}\n"
        f"Ban: {'⛔ ha' if u['banned'] else 'yo‘q'}"
    )
    action = ("✅ Bandan chiqarish", f"adm:unban:{uid}") if u["banned"] else ("⛔ Ban qilish", f"adm:ban:{uid}")
    return text, kb([action], [("🔎 Boshqa ID", "adm:user")], BACK)


@router.callback_query(F.data == "adm:user")
async def cb_user(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(FindUser.waiting)
    await edit_or_send(
        call,
        "👤 <b>Foydalanuvchini topish</b>\n\nFoydalanuvchi ID'sini yuboring yoki uning xabarini forward qiling.",
        kb(CANCEL),
    )
    await call.answer()


@router.message(FindUser.waiting)
async def user_got(message: Message, state: FSMContext) -> None:
    if isinstance(message.forward_origin, MessageOriginUser):
        uid = message.forward_origin.sender_user.id
    elif message.text and re.fullmatch(r"\s*\d+\s*", message.text):
        uid = int(message.text)
    else:
        await message.answer("⚠️ Raqamli ID yuboring yoki foydalanuvchi xabarini forward qiling.", reply_markup=kb(CANCEL))
        return
    await state.clear()
    text, markup = user_view(uid)
    await message.answer(text, reply_markup=markup)


@router.callback_query(F.data.regexp(r"^adm:(ban|unban):(\d+)$"))
async def cb_ban(call: CallbackQuery) -> None:
    action, uid = call.data.split(":")[1], int(call.data.split(":")[2])
    if action == "ban" and uid in ADMINS:
        await call.answer("Adminni ban qilib bo'lmaydi.", show_alert=True)
        return
    db.set_banned(uid, action == "ban")
    await call.answer("⛔ Ban qilindi" if action == "ban" else "✅ Bandan chiqarildi")
    text, markup = user_view(uid)
    await edit_or_send(call, text, markup)


# ---------------------------------------------------------------- eksport


@router.callback_query(F.data == "adm:export")
async def cb_export(call: CallbackQuery) -> None:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "first_name", "username", "lang", "joined_at", "last_seen", "blocked", "banned"])
    for u in db.all_users():
        w.writerow([
            u["id"], u["first_name"] or "", u["username"] or "", u["lang"] or u["tg_lang"] or "",
            fmt_time(u["joined_at"]), fmt_time(u["last_seen"]), u["blocked"], u["banned"],
        ])
    data = ("\ufeff" + buf.getvalue()).encode("utf-8")  # BOM: Excel o'zbek/rus harflarini to'g'ri ochadi
    await call.message.answer_document(
        BufferedInputFile(data, filename=f"users_{datetime.now():%Y%m%d_%H%M}.csv"),
        caption=f"📥 Jami: {len(db.all_users())} ta foydalanuvchi",
    )
    await call.answer()
