# O'rnatish va foydalanish qo'llanmasi

## Talablar

- Python 3.11 yoki undan yangi
- Telegram akkaunti (`my.telegram.org` dan `API_ID` va `API_HASH`)
- AI provayderining kaliti (Gemini, OpenAI yoki Groq)

## O'rnatish

```bash
cd telegram_userbot
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

`.env` faylida kamida shu uchtasi to'ldiriladi:

```dotenv
API_ID=123456
API_HASH=0123456789abcdef0123456789abcdef
AI_API_KEY=AIza...
```

## Ishga tushirish

```bash
python -m app.main --check   # sozlamalar va qatlamlarni tekshiradi
python -m app.main           # botni ishga tushiradi
```

Birinchi ishga tushishda Telegram telefon raqam va tasdiqlash kodini so'raydi.
Sessiya `userbot_session.session` faylida saqlanadi, keyingi safar so'ramaydi.

## Telegram buyruqlari

| Buyruq | Vazifasi |
|---|---|
| `.ai on` | butun tizimda AI'ni yoqadi |
| `.ai off` | butun tizimda AI'ni o'chiradi |
| `.ai on here` | faqat shu chatda yoqadi |
| `.ai off here` | faqat shu chatda o'chiradi |
| `.ai status` | holat, limit va statistika |
| `.clear` | shu chatning suhbat xotirasini tozalaydi |

Buyruqlar yuborilgandan keyin o'chiriladi, suhbatdosh ularni ko'rmaydi.

## Telegram'siz sinash

```bash
python -m demo.cli --offline          # soxta AI, tarmoqsiz
SPLIT_STRATEGY=whole python -m demo.cli --offline
HISTORY_BACKEND=json python -m demo.cli --offline
```

## REST API

```bash
AI_PROVIDER=demo python -m app.api        # http://127.0.0.1:8000/docs
```

Boshqa terminalda:

```bash
python scripts/demo_api.py health
python scripts/demo_api.py message
python scripts/demo_api.py chats
python scripts/demo_api.py paths
```

To'liq ma'lumotnoma: [`API.md`](API.md).

## Hujjatlarni yangilash

```bash
python scripts/gen_docs.py          # docs/API.md, docs/MODULLAR.md, docs/openapi.json
python scripts/gen_docs.py --check  # hujjat koddan orqada qolganmi
```

`API.md`, `MODULLAR.md` va `openapi.json` qo'lda tahrirlanmaydi — ular
kodning o'zidan yasaladi. Qo'lda yoziladigan hujjatlar: shu fayl va
[`ARXITEKTURA.md`](ARXITEKTURA.md).

## Testlar

```bash
pip install -r requirements-dev.txt
pytest -v
```

## Ko'p uchraydigan muammolar

| Muammo | Sababi va yechimi |
|---|---|
| `Sessiya fayli boshqa jarayon tomonidan band` | bot allaqachon boshqa terminalda ishlayapti — uni to'xtating |
| `address already in use` | port band: `python -m app.api --port 8765` |
| Javob kelmaydi | `AI_API_KEY` yo'q yoki limit tugagan: `.ai status` ni tekshiring |
| Bot eski xabarlarga javob bermayapti | `MAX_MSG_AGE` (300 s) dan eski xabarlar o'tkazib yuboriladi |
| Javob bir necha bo'lak bo'lib ketyapti | `SPLIT_STRATEGY=whole` qilib bitta xabarga o'tkazish mumkin |
