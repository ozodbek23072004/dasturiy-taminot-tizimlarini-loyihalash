# Ma'lumotlar bazasi

Tarix `SQLite` da saqlanadi: alohida server kerak emas, baza bitta fayl
(`userbot.db`), lekin SQL, tranzaksiya va indekslar haqiqiy.

## Sxema

| Jadval | Ustun | Turi | Izoh |
|---|---|---|---|
| `chats` | `chat_id` | INTEGER | asosiy kalit |
| `chats` | `updated` | REAL | oxirgi faollik vaqti (TTL uchun) |
| `chats` | `title` | TEXT | ixtiyoriy nom (v2 da qo'shilgan) |
| `messages` | `id` | INTEGER | avtomatik o'suvchi kalit |
| `messages` | `chat_id` | INTEGER | `chats` ga havola, CASCADE |
| `messages` | `role` | TEXT | `user` yoki `assistant` |
| `messages` | `content` | TEXT | xabar matni |
| `messages` | `created` | REAL | yozilgan vaqt |

Indekslar: `idx_messages_chat(chat_id, id)` — oxirgi xabarlarni olish uchun,
`idx_chats_updated(updated)` — TTL bo'yicha tozalash uchun.

## Migratsiyalar

Sxema versiyasi `PRAGMA user_version` da saqlanadi. `app/db/migrations.py`
da har bir versiya — SQL qadamlar ro'yxati:

```text
v1  chats va messages jadvallari, idx_messages_chat
v2  chats.title ustuni, idx_chats_updated
```

Qoidalar:

- migratsiya faqat oldinga ketadi, eskisi o'zgartirilmaydi;
- har bir versiya bitta tranzaksiyada bajariladi;
- bajarilgan versiya qayta bajarilmaydi (`pending()` bo'sh qaytaradi).

## Tranzaksiyalar

Savol va javob — ikkita alohida yozuv. Ular bitta tranzaksiyada yoziladi,
shuning uchun bazada "savolsiz javob" qolmaydi.

```python
with history.transaction() as conn:
    conn.execute("INSERT INTO messages ...")
    # xato bo'lsa hammasi qaytariladi
```

Python'ning `sqlite3` moduli eski rejimda `CREATE TABLE` ni tranzaksiyaga
qo'shmaydi. Shu sababli ulanish `isolation_level=None` bilan ochiladi va
`BEGIN`/`COMMIT` qo'lda beriladi — DDL ham, DML ham bir xil ishlaydi.

## Backendlarni almashtirish

`HistoryStore` portining uchta bajarilishi bor, tanlov `.env` da:

```dotenv
HISTORY_BACKEND=memory   # RAM — eng tez, qayta ishga tushganda yo'qoladi
HISTORY_BACKEND=json     # history.json fayli
HISTORY_BACKEND=sqlite   # userbot.db, tranzaksiya va indekslar bilan
```

Kod o'zgarmaydi: `container.py` dagi `build_history()` sozlamaga qarab
kerakli adapterni yasaydi.

## JSON dan ko'chirish

```bash
python scripts/migrate_json_to_sqlite.py --dry-run   # faqat sanaydi
python scripts/migrate_json_to_sqlite.py             # ko'chiradi
```

Ko'chirish bitta tranzaksiyada bajariladi: xato bo'lsa baza bo'sh qoladi.
Manba fayl o'chirilmaydi — tekshirib ko'rgach o'zingiz o'chirasiz.

## Tekshirish

```bash
python scripts/demo_db.py schema     # jadval, indeks, versiya
python scripts/demo_db.py demo       # yozish va o'qish
python scripts/demo_db.py rollback   # tranzaksiya qaytarilishi
pytest tests/test_db.py -v
```
