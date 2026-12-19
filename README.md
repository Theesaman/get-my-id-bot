# Get My ID bot

Telegram ID'larini topib beruvchi bot (Python, aiogram 3).

## Imkoniyatlar

- `/start`, `/id`: sizning ID, ism, username, til va Premium holatingiz
- Tugmalar orqali **foydalanuvchi, bot, premium foydalanuvchi, guruh, kanal, forum, o'z guruhingiz yoki kanalingizni** tanlab, ID'sini olasiz (birdaniga 10 tagacha foydalanuvchi)
- Forward qilingan xabar: foydalanuvchi, kanal yoki guruh ID'si (yashirin foydalanuvchida nima qilish kerakligini tushuntiradi)
- Kontakt yuborilsa, egasining ID'si
- Rasm, video, stiker, fayl, ovozli xabar yuborilsa, `file_id` va `file_unique_id`
- Guruhda `/id`: guruh ID, sizning ID, mavzu (topic) ID; xabarga reply qilinsa, o'sha odamning ID'si
- Bot guruhga qo'shilganda chat ID'sini o'zi yozadi
- Kanalda `/id` posti: kanal ID'si
- Inline rejim: istalgan chatda `@botingiz` deb yozib, ID'ingizni yuborasiz
- 3 til: o'zbek, rus, ingliz (`/lang`); til foydalanuvchining Telegram tilidan avtomatik tanlanadi

## Majburiy obuna

- `/start`, `/help`, `/lang` va oddiy matn obunasiz ishlaydi.
- Xizmatlardan biri ishlatilganda (ID olish, tanlash tugmalari, forward, kontakt, media, inline rejim) bot obunani tekshiradi. Obuna bo'lmagan foydalanuvchiga kanal tugmalari va **✅ Tekshirish** tugmasi chiqadi.
- Obuna tasdiqlangach, foydalanuvchi so'ragan xizmat o'zi bajariladi, qayta yuborish shart emas.
- Guruhdagi `/id` obunasiz ishlaydi.
- Kanallar admin paneldagi **📢 Majburiy kanallar** bo'limida boshqariladi. `.env` dagi `CHANNELS` faqat birinchi ishga tushishda bazaga yoziladi. **Bot har bir kanalda admin bo'lishi shart**, aks holda obunani tekshira olmaydi va foydalanuvchini o'tkazib yuboradi (logda ogohlantirish chiqadi).

## Admin panel

`.env` dagi `ADMINS` ga ID'ingizni yozing va botga `/admin` yuboring.

- **📊 Statistika**: jami, faol, botni bloklaganlar, ban qilinganlar; bugun / 7 / 30 kunda qo'shilganlar; tillar bo'yicha
- **📨 Reklama yuborish**: istalgan xabar (matn, rasm, video, fayl, ovozli xabar, forward). Oldin ko'rinishi chiqadi, tasdiqlagandan keyin yuboriladi
  - **🔗 Tugma qo'shish**: `Matn - https://havola`, bir qatorda bir nechta tugma `|` bilan
  - **↪️ Forward qilib yuborish**: kanal postini "Forwarded from" belgisi bilan yuboradi
  - Jarayon jonli ko'rsatiladi, **⛔ To'xtatish** tugmasi bor; botni bloklaganlar avtomatik belgilanadi
- **📢 Majburiy kanallar**: qo'shish (`@kanal`, havola yoki kanaldan post forward qilish), o'chirish. Bot kanalda admin bo'lmasa, qo'shishga ruxsat bermaydi
- **👤 Foydalanuvchi**: ID yoki forward orqali topish, ma'lumotlarini ko'rish, **ban / unban** (ban qilingan foydalanuvchiga bot javob bermaydi)
- **📥 CSV**: barcha foydalanuvchilar ro'yxati Excel'da ochiladigan fayl ko'rinishida
- `/cancel`: istalgan jarayonni bekor qiladi

Adminlarga majburiy obuna so'ralmaydi. Ma'lumotlar `bot.db` (SQLite) faylida saqlanadi; eski `users.json` birinchi ishga tushishda avtomatik ko'chiriladi.

## Ishga tushirish

1. @BotFather'da bot yarating va tokenni oling.
2. Inline rejim uchun BotFather'da: `/setinline` → botingiz → istalgan matn (masalan `ID`).
3. Guruhga qo'shilganda chat ID'sini yozishi uchun hech narsa kerak emas. Guruhda oddiy xabarlarni ham ko'rishi shart emas, faqat buyruqlar yetadi.
4. O'rnatish va ishga tushirish:

```bash
pip install -r requirements.txt
cp .env.example .env   # ichiga BOT_TOKEN ni yozing
python bot.py
```

