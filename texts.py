"""Bot matnlari: o'zbek, rus va ingliz tillarida."""

DEFAULT_LANG = "uz"

TEXTS = {
    "uz": {
        "btn_me": "🆔 Mening ID'im",
        "sub_required": (
            "🔒 <b>Botdan foydalanish uchun kanalimizga obuna bo'ling</b>\n\n"
            "Quyidagi kanallarga a'zo bo'ling, so'ng <b>✅ Tekshirish</b> tugmasini bosing."
        ),
        "btn_check": "✅ Tekshirish",
        "sub_not_yet": "❌ Siz hali barcha kanallarga obuna bo'lmadingiz.",
        "sub_ok": "✅ Rahmat! Obuna tasdiqlandi.",
        "inline_sub": "🔒 Avval kanalga obuna bo'ling",
        "start": (
            "👋 Salom, <b>{name}</b>!\n\n"
            "Men Telegram ID'larni tezda topib beraman:\n"
            "• sizning shaxsiy ID'ingiz\n"
            "• foydalanuvchi, bot, guruh va kanal ID'lari\n"
            "• forward qilingan xabar egasining ID'si\n"
            "• fayl, stiker va media file_id'lari\n\n"
            "Pastdagi tugmalardan birini bosing yoki menga istalgan xabarni forward qiling 👇"
        ),
        "me": "👤 <b>Siz haqingizda</b>",
        "help": (
            "ℹ️ <b>Yordam</b>\n\n"
            "<b>Shaxsiy chatda:</b>\n"
            "• /start — bosh menyu va sizning ID'ingiz\n"
            "• /id — sizning ID'ingiz\n"
            "• Tugmalar — foydalanuvchi, bot, guruh yoki kanalni tanlang va uning ID'sini oling\n"
            "• Xabarni forward qiling — asl yuboruvchi ID'si\n"
            "• Kontakt yuboring — kontakt egasining ID'si\n"
            "• Rasm, video, stiker, fayl yuboring — file_id\n"
            "• /lang — tilni o'zgartirish\n\n"
            "<b>Guruhda:</b>\n"
            "• /id — guruh va sizning ID'ingiz\n"
            "• Xabarga reply qilib /id — o'sha odamning ID'si\n\n"
            "<b>Istalgan chatda:</b>\n"
            "• <code>@{bot} </code> deb yozing — ID'ingizni yuborish"
        ),
        "btn_user": "👤 Foydalanuvchi",
        "btn_bot": "🤖 Bot",
        "btn_premium": "⭐ Premium foydalanuvchi",
        "btn_group": "👥 Guruh",
        "btn_channel": "📢 Kanal",
        "btn_forum": "💬 Forum",
        "btn_my_group": "🏠 Mening guruhim",
        "btn_my_channel": "📡 Mening kanalim",
        "placeholder": "Tanlang yoki xabar forward qiling",
        "shared_user": "👤 <b>Tanlangan foydalanuvchi</b>",
        "shared_chat": "💬 <b>Tanlangan chat</b>",
        "forward_user": "↪️ <b>Forward: foydalanuvchi</b>",
        "forward_hidden": (
            "🙈 <b>Forward: yashirin foydalanuvchi</b>\n\n"
            "Ism: {name}\n\n"
            "Bu foydalanuvchi maxfiylik sozlamalarida forward'larni yopgan, "
            "shuning uchun ID'sini olish mumkin emas.\n"
            "Yo'l: pastdagi <b>👤 Foydalanuvchi</b> tugmasi orqali uni tanlang."
        ),
        "forward_chat": "↪️ <b>Forward: guruh nomidan</b>",
        "forward_channel": "↪️ <b>Forward: kanal</b>",
        "contact": "📇 <b>Kontakt</b>",
        "contact_no_id": "📇 Bu kontakt Telegram'da ro'yxatdan o'tmagan, ID yo'q.",
        "media": "📎 <b>Media</b>",
        "group_info": "👥 <b>Chat</b>",
        "reply_user": "↩️ <b>Reply qilingan xabar egasi</b>",
        "added_to_group": "✅ Salom! Bu chat ID'si: <code>{id}</code>\n\n/id — batafsil.",
        "lang_choose": "🌐 Tilni tanlang:",
        "lang_set": "✅ Til o'zgartirildi.",
        "unknown": "🤔 Bu xabardan ID topilmadi. Xabarni forward qiling yoki tugmalardan foydalaning.",
        "inline_title": "Mening ID'im: {id}",
        "inline_desc": "Bosing — ID'ingiz chatga yuboriladi",
        "f_id": "ID",
        "f_name": "Ism",
        "f_title": "Nomi",
        "f_username": "Username",
        "f_lang": "Til",
        "f_premium": "Premium",
        "f_bot": "Bot",
        "f_type": "Turi",
        "f_msg_id": "Xabar ID",
        "f_thread": "Mavzu (topic) ID",
        "f_date": "Sana",
        "f_signature": "Imzo",
        "f_phone": "Telefon",
        "f_file_id": "file_id",
        "f_unique_id": "file_unique_id",
        "f_size": "Hajmi",
        "f_kind": "Turi",
        "yes": "ha",
        "no": "yo'q",
    },
    "ru": {
        "btn_me": "🆔 Мой ID",
        "sub_required": (
            "🔒 <b>Чтобы пользоваться ботом, подпишитесь на наш канал</b>\n\n"
            "Подпишитесь на каналы ниже и нажмите <b>✅ Проверить</b>."
        ),
        "btn_check": "✅ Проверить",
        "sub_not_yet": "❌ Вы ещё не подписались на все каналы.",
        "sub_ok": "✅ Спасибо! Подписка подтверждена.",
        "inline_sub": "🔒 Сначала подпишитесь на канал",
        "start": (
            "👋 Привет, <b>{name}</b>!\n\n"
            "Я быстро нахожу Telegram ID:\n"
            "• ваш личный ID\n"
            "• ID пользователей, ботов, групп и каналов\n"
            "• ID автора пересланного сообщения\n"
            "• file_id файлов, стикеров и медиа\n\n"
            "Нажмите кнопку ниже или перешлите мне любое сообщение 👇"
        ),
        "me": "👤 <b>Ваши данные</b>",
        "help": (
            "ℹ️ <b>Помощь</b>\n\n"
            "<b>В личке:</b>\n"
            "• /start — главное меню и ваш ID\n"
            "• /id — ваш ID\n"
            "• Кнопки — выберите пользователя, бота, группу или канал и получите ID\n"
            "• Перешлите сообщение — ID автора\n"
            "• Отправьте контакт — ID владельца\n"
            "• Отправьте фото, видео, стикер, файл — file_id\n"
            "• /lang — сменить язык\n\n"
            "<b>В группе:</b>\n"
            "• /id — ID группы и ваш ID\n"
            "• /id ответом на сообщение — ID этого человека\n\n"
            "<b>В любом чате:</b>\n"
            "• Наберите <code>@{bot} </code> — отправить свой ID"
        ),
        "btn_user": "👤 Пользователь",
        "btn_bot": "🤖 Бот",
        "btn_premium": "⭐ Премиум пользователь",
        "btn_group": "👥 Группа",
        "btn_channel": "📢 Канал",
        "btn_forum": "💬 Форум",
        "btn_my_group": "🏠 Моя группа",
        "btn_my_channel": "📡 Мой канал",
        "placeholder": "Выберите или перешлите сообщение",
        "shared_user": "👤 <b>Выбранный пользователь</b>",
        "shared_chat": "💬 <b>Выбранный чат</b>",
        "forward_user": "↪️ <b>Пересылка: пользователь</b>",
        "forward_hidden": (
            "🙈 <b>Пересылка: скрытый пользователь</b>\n\n"
            "Имя: {name}\n\n"
            "Пользователь скрыл пересылку в настройках приватности, ID получить нельзя.\n"
            "Решение: выберите его кнопкой <b>👤 Пользователь</b> ниже."
        ),
        "forward_chat": "↪️ <b>Пересылка: от имени группы</b>",
        "forward_channel": "↪️ <b>Пересылка: канал</b>",
        "contact": "📇 <b>Контакт</b>",
        "contact_no_id": "📇 Этот контакт не зарегистрирован в Telegram, ID нет.",
        "media": "📎 <b>Медиа</b>",
        "group_info": "👥 <b>Чат</b>",
        "reply_user": "↩️ <b>Автор сообщения</b>",
        "added_to_group": "✅ Привет! ID этого чата: <code>{id}</code>\n\n/id — подробнее.",
        "lang_choose": "🌐 Выберите язык:",
        "lang_set": "✅ Язык изменён.",
        "unknown": "🤔 В этом сообщении нет ID. Перешлите сообщение или используйте кнопки.",
        "inline_title": "Мой ID: {id}",
        "inline_desc": "Нажмите — ID отправится в чат",
        "f_id": "ID",
        "f_name": "Имя",
        "f_title": "Название",
        "f_username": "Username",
        "f_lang": "Язык",
        "f_premium": "Премиум",
        "f_bot": "Бот",
        "f_type": "Тип",
        "f_msg_id": "ID сообщения",
        "f_thread": "ID темы",
        "f_date": "Дата",
        "f_signature": "Подпись",
        "f_phone": "Телефон",
        "f_file_id": "file_id",
        "f_unique_id": "file_unique_id",
        "f_size": "Размер",
        "f_kind": "Тип",
        "yes": "да",
        "no": "нет",
    },
    "en": {
        "btn_me": "🆔 My ID",
        "sub_required": (
            "🔒 <b>Subscribe to our channel to use the bot</b>\n\n"
            "Join the channels below, then tap <b>✅ Check</b>."
        ),
        "btn_check": "✅ Check",
        "sub_not_yet": "❌ You haven't joined all the channels yet.",
        "sub_ok": "✅ Thanks! Subscription confirmed.",
        "inline_sub": "🔒 Subscribe to the channel first",
        "start": (
            "👋 Hi, <b>{name}</b>!\n\n"
            "I find Telegram IDs fast:\n"
            "• your personal ID\n"
            "• IDs of users, bots, groups and channels\n"
            "• the original sender of a forwarded message\n"
            "• file_id of files, stickers and media\n\n"
            "Tap a button below or forward me any message 👇"
        ),
        "me": "👤 <b>About you</b>",
        "help": (
            "ℹ️ <b>Help</b>\n\n"
            "<b>In private chat:</b>\n"
            "• /start — main menu and your ID\n"
            "• /id — your ID\n"
            "• Buttons — pick a user, bot, group or channel to get its ID\n"
            "• Forward a message — original sender ID\n"
            "• Send a contact — owner's ID\n"
            "• Send a photo, video, sticker, file — file_id\n"
            "• /lang — change language\n\n"
            "<b>In groups:</b>\n"
            "• /id — group ID and your ID\n"
            "• /id as a reply — that person's ID\n\n"
            "<b>In any chat:</b>\n"
            "• Type <code>@{bot} </code> — share your ID"
        ),
        "btn_user": "👤 User",
        "btn_bot": "🤖 Bot",
        "btn_premium": "⭐ Premium user",
        "btn_group": "👥 Group",
        "btn_channel": "📢 Channel",
        "btn_forum": "💬 Forum",
        "btn_my_group": "🏠 My group",
        "btn_my_channel": "📡 My channel",
        "placeholder": "Pick one or forward a message",
        "shared_user": "👤 <b>Selected user</b>",
        "shared_chat": "💬 <b>Selected chat</b>",
        "forward_user": "↪️ <b>Forwarded from user</b>",
        "forward_hidden": (
            "🙈 <b>Forwarded from hidden user</b>\n\n"
            "Name: {name}\n\n"
            "This user hides forwards in privacy settings, so the ID is not available.\n"
            "Workaround: pick them with the <b>👤 User</b> button below."
        ),
        "forward_chat": "↪️ <b>Forwarded on behalf of a group</b>",
        "forward_channel": "↪️ <b>Forwarded from channel</b>",
        "contact": "📇 <b>Contact</b>",
        "contact_no_id": "📇 This contact is not on Telegram, no ID.",
        "media": "📎 <b>Media</b>",
        "group_info": "👥 <b>Chat</b>",
        "reply_user": "↩️ <b>Replied message author</b>",
        "added_to_group": "✅ Hi! This chat's ID: <code>{id}</code>\n\n/id — details.",
        "lang_choose": "🌐 Choose a language:",
        "lang_set": "✅ Language changed.",
        "unknown": "🤔 No ID found in this message. Forward a message or use the buttons.",
        "inline_title": "My ID: {id}",
        "inline_desc": "Tap to send your ID to the chat",
        "f_id": "ID",
        "f_name": "Name",
        "f_title": "Title",
        "f_username": "Username",
        "f_lang": "Language",
        "f_premium": "Premium",
        "f_bot": "Bot",
        "f_type": "Type",
        "f_msg_id": "Message ID",
        "f_thread": "Topic ID",
        "f_date": "Date",
        "f_signature": "Signature",
        "f_phone": "Phone",
        "f_file_id": "file_id",
        "f_unique_id": "file_unique_id",
        "f_size": "Size",
        "f_kind": "Kind",
        "yes": "yes",
        "no": "no",
    },
}

LANG_NAMES = {"uz": "🇺🇿 O'zbekcha", "ru": "🇷🇺 Русский", "en": "🇬🇧 English"}


def t(lang: str, key: str, **kw) -> str:
    text = TEXTS.get(lang, TEXTS[DEFAULT_LANG]).get(key) or TEXTS[DEFAULT_LANG][key]
    return text.format(**kw) if kw else text
