"""Get My ID bot — Telegram ID'larini topib beruvchi bot (aiogram 3)."""

import asyncio
import logging
from html import escape
from pathlib import Path
from typing import Any

from aiogram import BaseMiddleware, Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ChatMemberStatus, ChatType, ParseMode
from aiogram.filters import Command, CommandStart, ChatMemberUpdatedFilter, JOIN_TRANSITION
from aiogram.types import (
    BotCommand,
    BotCommandScopeChat,
    CallbackQuery,
    Chat,
    ChatMemberUpdated,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQuery,
    InlineQueryResultArticle,
    InlineQueryResultsButton,
    InputTextMessageContent,
    KeyboardButton,
    KeyboardButtonRequestChat,
    KeyboardButtonRequestUsers,
    Message,
    MessageOriginChannel,
    MessageOriginChat,
    MessageOriginHiddenUser,
    MessageOriginUser,
    ReplyKeyboardMarkup,
    TelegramObject,
    User,
)

import admin
import db
from web import start_web_server
from config import ADMINS, BOT_TOKEN, DB_PATH, is_admin
from subscription import PENDING, SubscriptionMiddleware, load_channels, missing_channels, sub_keyboard
from texts import DEFAULT_LANG, LANG_NAMES, TEXTS, t

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
router = Router()
SUB = {"sub": True}  # bu belgi bor handlerlar majburiy obunadan keyin ishlaydi

# ---------------------------------------------------------------- til


def get_lang(user: User | None) -> str:
    if user is None:
        return DEFAULT_LANG
    saved = db.get_saved_lang(user.id)
    if saved:
        return saved
    code = (user.language_code or "")[:2]
    return code if code in TEXTS else DEFAULT_LANG


set_lang = db.set_lang


class TrackUsersMiddleware(BaseMiddleware):
    """Shaxsiy chat va inline'da yozgan har bir foydalanuvchini bazaga yozadi, ban qilinganlarni to'xtatadi."""

    async def __call__(self, handler, event: TelegramObject, data: dict[str, Any]) -> Any:
        user: User | None = data.get("event_from_user")
        chat: Chat | None = data.get("event_chat")
        if user and not user.is_bot and (chat is None or chat.type == ChatType.PRIVATE):
            if db.is_banned(user.id) and not is_admin(user.id):
                return None  # ban qilingan: javob bermaymiz
            if getattr(event, "my_chat_member", None) is None:
                db.touch_user(user.id, user.first_name, user.username, user.language_code)
        return await handler(event, data)


# ---------------------------------------------------------------- formatlash


def line(label: str, value) -> str:
    return f"{label}: <code>{escape(str(value))}</code>"


def full_name(first: str | None, last: str | None) -> str:
    return " ".join(p for p in (first, last) if p) or "—"


def user_card(lang: str, title: str, u: User) -> str:
    rows = [
        title,
        "",
        line(t(lang, "f_id"), u.id),
        f"{t(lang, 'f_name')}: {escape(full_name(u.first_name, u.last_name))}",
    ]
    if u.username:
        rows.append(f"{t(lang, 'f_username')}: @{escape(u.username)}")
    if u.language_code:
        rows.append(f"{t(lang, 'f_lang')}: {escape(u.language_code)}")
    rows.append(f"{t(lang, 'f_premium')}: {t(lang, 'yes') if u.is_premium else t(lang, 'no')}")
    if u.is_bot:
        rows.append(f"{t(lang, 'f_bot')}: {t(lang, 'yes')}")
    return "\n".join(rows)


def chat_card(lang: str, title: str, c: Chat, extra: list[str] | None = None) -> str:
    rows = [title, "", line(t(lang, "f_id"), c.id)]
    name = c.title or full_name(c.first_name, c.last_name)
    rows.append(f"{t(lang, 'f_title')}: {escape(name)}")
    if c.username:
        rows.append(f"{t(lang, 'f_username')}: @{escape(c.username)}")
    rows.append(f"{t(lang, 'f_type')}: {c.type}")
    rows.extend(extra or [])
    return "\n".join(rows)


# ---------------------------------------------------------------- klaviaturalar

REQ_USER, REQ_BOT, REQ_PREMIUM, REQ_GROUP, REQ_CHANNEL, REQ_FORUM, REQ_MY_GROUP, REQ_MY_CHANNEL = range(1, 9)


def main_keyboard(lang: str) -> ReplyKeyboardMarkup:
    def users(req_id: int, key: str, **kw) -> KeyboardButton:
        return KeyboardButton(
            text=t(lang, key),
            request_users=KeyboardButtonRequestUsers(
                request_id=req_id, max_quantity=10, request_name=True, request_username=True, **kw
            ),
        )

    def chat(req_id: int, key: str, **kw) -> KeyboardButton:
        return KeyboardButton(
            text=t(lang, key),
            request_chat=KeyboardButtonRequestChat(
                request_id=req_id, request_title=True, request_username=True, **kw
            ),
        )

    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t(lang, "btn_me"))],
            [users(REQ_USER, "btn_user", user_is_bot=False), users(REQ_BOT, "btn_bot", user_is_bot=True)],
            [users(REQ_PREMIUM, "btn_premium", user_is_bot=False, user_is_premium=True)],
            [chat(REQ_GROUP, "btn_group", chat_is_channel=False), chat(REQ_CHANNEL, "btn_channel", chat_is_channel=True)],
            [
                chat(REQ_FORUM, "btn_forum", chat_is_channel=False, chat_is_forum=True),
                chat(REQ_MY_GROUP, "btn_my_group", chat_is_channel=False, chat_is_created=True),
            ],
            [chat(REQ_MY_CHANNEL, "btn_my_channel", chat_is_channel=True, chat_is_created=True)],
        ],
        resize_keyboard=True,
        input_field_placeholder=t(lang, "placeholder"),
    )


LANG_PROMPT = "🌐 Tilni tanlang\n🌐 Выберите язык\n🌐 Choose a language"


def lang_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=name, callback_data=f"lang:{code}")] for code, name in LANG_NAMES.items()]
    )


private = F.chat.type == ChatType.PRIVATE
groups = F.chat.type.in_({ChatType.GROUP, ChatType.SUPERGROUP})
ME_BUTTONS = {t(code, "btn_me") for code in TEXTS}


async def send_sub_prompt(message: Message, missing) -> None:
    lang = get_lang(message.from_user)
    await message.answer(t(lang, "sub_required"), reply_markup=sub_keyboard(missing, t(lang, "btn_check")))


router.message.middleware(SubscriptionMiddleware(prompt=send_sub_prompt))


@router.callback_query(F.data == "subcheck")
async def cb_subcheck(call: CallbackQuery, bot: Bot) -> None:
    lang = get_lang(call.from_user)
    missing = await missing_channels(bot, call.from_user.id)
    if missing:
        await call.answer(t(lang, "sub_not_yet"), show_alert=True)
        try:  # faqat qolgan kanallarni ko'rsatamiz
            await call.message.edit_reply_markup(reply_markup=sub_keyboard(missing, t(lang, "btn_check")))
        except Exception:
            pass
        return
    await call.answer(t(lang, "sub_ok"))
    try:
        await call.message.delete()
    except Exception:
        pass
    pending = PENDING.pop(call.from_user.id, None)
    if pending:  # obunadan oldin so'ralgan xizmatni endi bajaramiz
        handler, event, data = pending
        await handler(event, data)
    else:
        await call.message.answer(t(lang, "sub_ok"), reply_markup=main_keyboard(lang))

# ---------------------------------------------------------------- shaxsiy chat


@router.message(CommandStart(), private)
async def cmd_start(message: Message) -> None:
    if not db.get_saved_lang(message.from_user.id):
        # birinchi marta: avval til tanlanadi, salomlashish tanlangandan keyin chiqadi (cb_lang)
        await message.answer(LANG_PROMPT, reply_markup=lang_keyboard())
        return
    lang = get_lang(message.from_user)
    await message.answer(
        t(lang, "start", name=escape(message.from_user.first_name)),
        reply_markup=main_keyboard(lang),
    )


@router.message(Command("id", "me"), private, flags=SUB)
@router.message(F.text.in_(ME_BUTTONS), private, flags=SUB)
async def cmd_id_private(message: Message) -> None:
    lang = get_lang(message.from_user)
    await message.answer(user_card(lang, t(lang, "me"), message.from_user), reply_markup=main_keyboard(lang))


@router.message(Command("help"))
async def cmd_help(message: Message, bot: Bot) -> None:
    lang = get_lang(message.from_user)
    me = await bot.me()
    await message.answer(t(lang, "help", bot=me.username))


@router.message(Command("lang", "language"), private)
async def cmd_lang(message: Message) -> None:
    await message.answer(t(get_lang(message.from_user), "lang_choose"), reply_markup=lang_keyboard())


@router.callback_query(F.data.startswith("lang:"))
async def cb_lang(call: CallbackQuery) -> None:
    code = call.data.split(":", 1)[1]
    if code not in TEXTS:
        await call.answer()
        return
    set_lang(call.from_user.id, code)
    await call.message.edit_text(t(code, "lang_set"))
    await call.message.answer(t(code, "start", name=escape(call.from_user.first_name)), reply_markup=main_keyboard(code))
    await call.answer()


@router.message(F.users_shared, private, flags=SUB)
async def on_users_shared(message: Message) -> None:
    lang = get_lang(message.from_user)
    blocks = []
    for u in message.users_shared.users:
        rows = [line(t(lang, "f_id"), u.user_id)]
        name = full_name(u.first_name, u.last_name)
        if name != "—":
            rows.append(f"{t(lang, 'f_name')}: {escape(name)}")
        if u.username:
            rows.append(f"{t(lang, 'f_username')}: @{escape(u.username)}")
        blocks.append("\n".join(rows))
    await message.answer(t(lang, "shared_user") + "\n\n" + "\n\n".join(blocks))


@router.message(F.chat_shared, private, flags=SUB)
async def on_chat_shared(message: Message) -> None:
    lang = get_lang(message.from_user)
    c = message.chat_shared
    rows = [t(lang, "shared_chat"), "", line(t(lang, "f_id"), c.chat_id)]
    if c.title:
        rows.append(f"{t(lang, 'f_title')}: {escape(c.title)}")
    if c.username:
        rows.append(f"{t(lang, 'f_username')}: @{escape(c.username)}")
    await message.answer("\n".join(rows))


@router.message(F.forward_origin, private, flags=SUB)
async def on_forward(message: Message) -> None:
    lang = get_lang(message.from_user)
    o = message.forward_origin
    date_row = f"{t(lang, 'f_date')}: {o.date:%Y-%m-%d %H:%M} UTC"
    if isinstance(o, MessageOriginUser):
        text = user_card(lang, t(lang, "forward_user"), o.sender_user) + "\n" + date_row
    elif isinstance(o, MessageOriginHiddenUser):
        text = t(lang, "forward_hidden", name=escape(o.sender_user_name))
    elif isinstance(o, MessageOriginChat):
        extra = [date_row]
        if o.author_signature:
            extra.append(f"{t(lang, 'f_signature')}: {escape(o.author_signature)}")
        text = chat_card(lang, t(lang, "forward_chat"), o.sender_chat, extra)
    elif isinstance(o, MessageOriginChannel):
        extra = [line(t(lang, "f_msg_id"), o.message_id), date_row]
        if o.author_signature:
            extra.append(f"{t(lang, 'f_signature')}: {escape(o.author_signature)}")
        text = chat_card(lang, t(lang, "forward_channel"), o.chat, extra)
    else:
        text = t(lang, "unknown")
    await message.answer(text)


@router.message(F.contact, private, flags=SUB)
async def on_contact(message: Message) -> None:
    lang = get_lang(message.from_user)
    c = message.contact
    if not c.user_id:
        await message.answer(t(lang, "contact_no_id"))
        return
    rows = [
        t(lang, "contact"),
        "",
        line(t(lang, "f_id"), c.user_id),
        f"{t(lang, 'f_name')}: {escape(full_name(c.first_name, c.last_name))}",
        f"{t(lang, 'f_phone')}: {escape(c.phone_number)}",
    ]
    await message.answer("\n".join(rows))


MEDIA_KINDS = ("animation", "audio", "document", "sticker", "video", "video_note", "voice", "photo")


@router.message(private, F.content_type.in_(set(MEDIA_KINDS)), flags=SUB)
async def on_media(message: Message) -> None:
    lang = get_lang(message.from_user)
    for kind in MEDIA_KINDS:
        obj = getattr(message, kind, None)
        if obj:
            break
    if kind == "photo":
        obj = obj[-1]  # eng katta o'lcham
    rows = [
        t(lang, "media"),
        "",
        f"{t(lang, 'f_kind')}: {kind}",
        line(t(lang, "f_file_id"), obj.file_id),
        line(t(lang, "f_unique_id"), obj.file_unique_id),
    ]
    if getattr(obj, "file_size", None):
        rows.append(f"{t(lang, 'f_size')}: {obj.file_size / 1024:.1f} KB")
    if kind == "sticker" and obj.set_name:
        rows.append(f"Sticker set: <code>{escape(obj.set_name)}</code>")
    await message.answer("\n".join(rows))


@router.message(private)
async def on_other_private(message: Message) -> None:
    lang = get_lang(message.from_user)
    await message.answer(t(lang, "unknown"), reply_markup=main_keyboard(lang))


# ---------------------------------------------------------------- guruhlar


@router.message(Command("id", "me", "start"), groups)
async def cmd_id_group(message: Message) -> None:
    lang = get_lang(message.from_user)
    extra = []
    if message.message_thread_id and message.is_topic_message:
        extra.append(line(t(lang, "f_thread"), message.message_thread_id))
    parts = [chat_card(lang, t(lang, "group_info"), message.chat, extra)]

    if message.sender_chat:  # anonim admin yoki kanal nomidan yozilgan
        parts.append(chat_card(lang, "🎭 <b>sender_chat</b>", message.sender_chat))
    elif message.from_user:
        parts.append(user_card(lang, t(lang, "me"), message.from_user))

    r = message.reply_to_message
    if r and not (r.forum_topic_created and r.message_id == message.message_thread_id):
        if r.sender_chat:
            parts.append(chat_card(lang, t(lang, "reply_user"), r.sender_chat))
        elif r.from_user:
            parts.append(user_card(lang, t(lang, "reply_user"), r.from_user))
    await message.reply("\n\n".join(parts))


@router.my_chat_member(F.chat.type == ChatType.PRIVATE)
async def on_private_status(event: ChatMemberUpdated) -> None:
    """Foydalanuvchi botni bloklasa yoki qayta ishga tushirsa."""
    blocked = event.new_chat_member.status == ChatMemberStatus.KICKED
    db.touch_user(event.from_user.id, event.from_user.first_name, event.from_user.username, event.from_user.language_code)
    db.set_blocked(event.from_user.id, blocked)


@router.my_chat_member(ChatMemberUpdatedFilter(member_status_changed=JOIN_TRANSITION))
async def on_bot_added(event: ChatMemberUpdated, bot: Bot) -> None:
    if event.chat.type == ChatType.PRIVATE:
        return
    lang = get_lang(event.from_user)
    try:
        await bot.send_message(event.chat.id, t(lang, "added_to_group", id=event.chat.id))
    except Exception:  # kanalda post huquqi bo'lmasligi mumkin
        logging.info("Chatga yozib bo'lmadi: %s", event.chat.id)


@router.channel_post(Command("id"))
async def cmd_id_channel(post: Message) -> None:
    await post.reply(chat_card(DEFAULT_LANG, "📢 <b>Kanal</b>", post.chat))


# ---------------------------------------------------------------- inline rejim


@router.inline_query()
async def on_inline(query: InlineQuery, bot: Bot) -> None:
    lang = get_lang(query.from_user)
    if await missing_channels(bot, query.from_user.id):
        await query.answer(
            [], cache_time=0, is_personal=True,
            button=InlineQueryResultsButton(text=t(lang, "inline_sub"), start_parameter="sub"),
        )
        return
    u = query.from_user
    result = InlineQueryResultArticle(
        id="my_id",
        title=t(lang, "inline_title", id=u.id),
        description=t(lang, "inline_desc"),
        input_message_content=InputTextMessageContent(
            message_text=user_card(lang, t(lang, "me"), u), parse_mode=ParseMode.HTML
        ),
    )
    await query.answer([result], cache_time=0, is_personal=True)


# ---------------------------------------------------------------- ishga tushirish


async def main() -> None:
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN topilmadi: .env faylga yoki hosting paneliga BOT_TOKEN=... yozing")
    await start_web_server()  # faqat PORT bo'lsa (Render); birinchi bo'lib, health check tez o'tishi uchun
    db.connect(DB_PATH)
    logging.info("Baza: %s", DB_PATH)
    moved = db.import_legacy_langs(Path("users.json"))
    if moved:
        logging.info("users.json dan %s ta foydalanuvchi bazaga ko'chirildi", moved)
    if not ADMINS:
        logging.warning("ADMINS bo'sh: admin panel hech kimga ochilmaydi. .env ga ADMINS=sizning_id yozing")
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await load_channels(bot)
    dp = Dispatcher()
    dp.update.outer_middleware(TrackUsersMiddleware())
    dp.include_router(admin.router)  # admin birinchi: uning holatlari (reklama va h.k.) ustun turadi
    dp.include_router(router)
    commands = [
        BotCommand(command="start", description="Bosh menyu / Главное меню"),
        BotCommand(command="id", description="Mening ID'im / Мой ID"),
        BotCommand(command="lang", description="Til / Язык / Language"),
        BotCommand(command="help", description="Yordam / Помощь"),
    ]
    await bot.set_my_commands(commands)
    for admin_id in ADMINS:  # adminlar menyusida /admin ham ko'rinadi
        try:
            await bot.set_my_commands(
                commands + [BotCommand(command="admin", description="🛠 Admin panel")],
                scope=BotCommandScopeChat(chat_id=admin_id),
            )
        except Exception:
            logging.warning("Admin %s botni hali /start qilmagan", admin_id)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
