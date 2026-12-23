# Dasturiy ta'minot tizimlarini loyihalash

[![CI](https://github.com/ozodbek23072004/dasturiy-taminot-tizimlarini-loyihalash/actions/workflows/ci.yml/badge.svg)](https://github.com/ozodbek23072004/dasturiy-taminot-tizimlarini-loyihalash/actions/workflows/ci.yml)

Amaliy laboratoriya ishlari to'plami va ulardan biri sifatida yozilgan amaliy loyiha — **Telegram AI Userbot**.

## Papka tuzilmasi

```text
.
├── README.md                  # ushbu fayl
├── .github/workflows/ci.yml   # uzluksiz integratsiya
├── REJA_L1_L5.md              # L1–L5 uchun batafsil ish rejasi (skrinshot joylari bilan)
├── Pasted image.png           # laboratoriya mashg'ulotlari jadvali (L1–L15)
├── laboratoriya_ishlari/      # laboratoriya hisobotlari (docx)
│   ├── Laboratoriya_ishi_1.docx
│   ├── Laboratoriya_ishi_2.docx
│   ├── Laboratoriya_ishi_3.docx
│   ├── Laboratoriya_ishi_4.docx
│   ├── Laboratoriya_ishi_5.docx
│   ├── Laboratoriya_ishi_6.docx
│   ├── Laboratoriya_ishi_7.docx
│   ├── Laboratoriya_ishi_8.docx
│   ├── Laboratoriya_ishi_9.docx
│   └── Laboratoriya_ishi_10.docx
└── telegram_userbot/          # amaliy loyiha (Telethon + OpenAI)
    ├── README.md            # to'liq o'rnatish va foydalanish qo'llanmasi
    ├── run.sh               # bir buyruq bilan ishga tushirish
    ├── app/
    │   ├── domain/            # obyektlar, qoidalar, splitting (Strategy)
    │   ├── ports/             # interfeyslar: AIProvider, MessageSender, ...
    │   ├── usecases/          # ShouldReply, GenerateReply, DeliverReply, Debounce
    │   ├── adapters/          # Telethon, OpenAI, DemoAI, Memory/JsonHistory
    │   ├── api/               # REST API: FastAPI, Swagger, /health /chats, kalit+rol
    │   ├── db/                # SQLite ulanishi va sxema migratsiyalari
    │   ├── events/            # hodisalar shinasi va ishlovchilar
    │   ├── monitoring/        # metrika, so'rov jurnali, Prometheus
    │   ├── config.py          # Settings — Singleton (DATA_DIR)
    │   ├── factories.py       # Factory: provayder, tarix, bo'laklash
    │   ├── container.py       # composition root (DI)
    │   ├── handlers.py        # Telegram voqealari
    │   └── main.py
    ├── demo/                  # konsol interfeys va obyektlar ko'rgazmasi
    ├── docs/                  # texnik hujjatlar (API, arxitektura, qo'llanma)
    ├── scripts/               # demo va hujjat generatori
    ├── tests/                 # pytest testlari
    ├── Dockerfile           # ikki bosqichli obraz
    ├── docker-compose.yml   # api + bot xizmatlari
    ├── .dockerignore
    ├── pytest.ini           # test markerlari (unit / integration)
    ├── bot.py
    ├── requirements.txt
    ├── .env.example
    └── .gitignore
```

## Laboratoriya ishlari

Jadval (`Pasted image.png`) bo'yicha mashg'ulotlar L1–L15 ni tashkil qiladi, har biri 2 soat. `laboratoriya_ishlari/` papkasida L1–L15 hisobotlari mavjud. L1–L5 bo'yicha qadam-baqadam reja va skrinshot joylari [`REJA_L1_L5.md`](REJA_L1_L5.md) faylida:

| L | Mavzu | Hisobot |
|---|---|---|
| L1 | Dasturiy loyiha uchun versiyalarni boshqarish va jamoa bilan ishlash | ✅ |
| L2 | Dasturiy tizim loyihasining boshlang'ich dasturiy tuzilmasini shakllantirish | ✅ |
| L3 | Toza va oltiyoqlama arxitektura asosida tizimni ishlab chiqish | ✅ |
| L4 | Predmet sohasi obyektlari, xizmatlari va interfeyslarini loyihalash | ✅ |
| L5 | Bog'liqliklar boshqarish va loyihalash andozalarini qo'llash | ✅ |
| L6 | REST tamoyillari asosida amaliy dasturlash interfeysini ishlab chiqish | ✅ |
| L7 | Dasturiy xizmatlar interfeyslarini tavsiflash va texnik hujjatlar | ✅ |
| L8 | Ma'lumotlar bazasi bilan ishlash, migratsiya va tranzaksiyalar | ✅ |
| L9 | Hodisaga asoslangan modul va xabar almashinuv mexanizmi | ✅ |
| L10 | Konteynerlashtirish asosida loyihalash muhitini shakllantirish | ✅ |
| L11 | Tizimni birlik va integratsion sinovlardan o'tkazish | ✅ |
| L12 | Uzluksiz integratsiyalash va avtomatlashtirilgan sinov jarayoni | ✅ |
| L13 | Foydalanuvchini autentifikatsiyalash va vakolatlarni boshqarish | ✅ |
| L14 | Jurnal yuritish, ko'rsatkichlarni yig'ish va monitoring | ✅ |
| L15 | Kompleks integratsiyalash, sinovdan o'tkazish va natijalar tahlili | ✅ |

## Amaliy loyiha: Telegram AI Userbot

[Muloqot paneli](https://tgai.ozodbek.codes) orqali Telegram akkauntlarini boshqarish, tanlangan chat va guruhlarga AI javoblarini yoqish va kanallarga rasmli postlarni jadval asosida joylash mumkin. `main` ga push qilinganda GitHub Actions tekshiruvlaridan o‘tgan versiya avtomatik ravishda Serfayz VPS ga chiqariladi.

**Konsol rejimi imkoniyatlari**

- `telethon` orqali shaxsiy akkauntga ulanish (`API_ID` / `API_HASH`)
- **Insoniy javob**: javob uzunligiga qarab 1–3 ta qisqa xabarga bo'linadi, real yozish tezligida "yozmoqda..." ko'rsatiladi, o'qish pauzalari qo'shiladi
- **Anti-ban himoyasi**: daqiqa/soat limitlari (`MAX_RPM`, `MAX_RPH`), `FloodWait` ga chidamlilik, AI kalitlar sovutish tizimi
- **Aqlli xotira**: har bir foydalanuvchi uchun oxirgi `HISTORY_SIZE` xabar, 6 soatdan keyin avtomatik tozalanadi
- **Debounce**: ketma-ket yozilgan xabarlar bitta so'rovga jamlanadi va bitta javob beriladi
- **Holat saqlash**: `.ai off` restartdan keyin ham esda qoladi (`state.json`)
- **Xavfsizlik**: eski xabarlarga javob bermaydi, `ONLY_CONTACTS` rejimi, `IGNORED_IDS` ro'yxati
- **Log rotatsiya**: `bot.log` fayli avtomatik aylanadi (2 MB × 3)
- Boshqaruv: `.ai on` / `.ai off` / `.ai on here` / `.ai off here` / `.ai status` / `.clear`

**Ishga tushirish**

[Muhitni sozlagach](telegram_userbot/README.md) panelni quyidagi skript bilan oching.

```bash
cd telegram_userbot
./run.sh          # botni ishga tushiradi
./run.sh --check  # sozlamalarni tekshiradi (tarmoqsiz)
```

Konsol rejimi uchun:

```bash
cd telegram_userbot
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # API_ID, API_HASH, AI_API_KEY ni to'ldiring
python -m app.main        # birinchi ishga tushishda telefon raqami + kod so'raydi
```

Batafsil foydalanish qo'llanmasi: [`telegram_userbot/README.md`](telegram_userbot/README.md).

**Telegram'siz sinash**

Yadro Telegram'ni bilmagani uchun uni konsoldan ham ishlatish mumkin:

```bash
python -m app.main --check      # qatlamlar va DI holati
python -m demo.inspect_domain   # obyektlar jadvali va validatsiya namunalari
python -m demo.cli --offline    # savol-javob (soxta AI, tarmoqsiz)
SPLIT_STRATEGY=whole python -m demo.cli --offline   # javob bitta xabar bo'lib ketadi
HISTORY_BACKEND=json python -m demo.cli --offline   # tarix history.json ga yoziladi
HISTORY_BACKEND=sqlite python -m demo.cli --offline # tarix userbot.db ga yoziladi
pip install -r requirements-dev.txt && pytest -v
```

**Sinovlar**

Birlik va integratsion testlar birgalikda ishlaydi, report esa qamrovni ham
ko'rsatadi:

```bash
pytest -q                        # hammasi
pytest -q -m unit                # faqat birlik
pytest -q -m integration         # faqat integratsiya
python scripts/test_report.py --check   # CI uchun qisqa hisobot
python scripts/ci.py                     # CI qadamlarini lokal takrorlash
```

**REST API**

Yadro ustida HTTP interfeysi ham bor — Swagger hujjati bilan:

```bash
AI_PROVIDER=demo python -m app.api      # http://127.0.0.1:8000/docs
python scripts/demo_api.py health       # boshqa terminalda
python scripts/demo_api.py message
python scripts/demo_api.py chats
python scripts/demo_api.py paths        # OpenAPI yo'llari jadvali
python scripts/demo_auth.py             # kalit va rollar jadvali
python scripts/demo_metrics.py          # jurnal va Prometheus ko'rsatkichlari
python scripts/demo_final.py            # kompleks integratsiya va natijalar
```

| Metod | Yo'l | Kerakli rol | Vazifasi |
|---|---|---|---|
| GET | `/health` | — | xizmat holati: provayder, model, uptime |
| GET | `/metrics` | — | Prometheus ko'rsatkichlari (scrape) |
| GET | `/whoami` | viewer | kalit qaysi rolga ega |
| GET | `/chats` | viewer | tarixi bor chatlar ro'yxati |
| GET | `/chats/{chat_id}/messages` | viewer | chat tarixi |
| POST | `/chats/{chat_id}/messages` | operator | xabar yuborish va AI javobi |
| DELETE | `/chats/{chat_id}` | admin | tarixni tozalash |

API kalit bilan himoyalanadi: so'rovda `X-API-Key` sarlavhasi yuboriladi.
Kalitlar `.env` dagi `API_KEYS` o'zgaruvchisida `kalit:rol` ko'rinishida
turadi. Bo'sh bo'lsa himoya o'chiq qoladi (lokal ishlab chiqish uchun).
Batafsil: [`AUTENTIFIKATSIYA.md`](telegram_userbot/docs/AUTENTIFIKATSIYA.md).

**Konteynerda ishga tushirish**

```bash
docker build -t telegram-userbot:1.0 .
docker compose up -d api                 # http://127.0.0.1:8765/docs
docker compose --profile bot up -d       # userbot ham qo'shiladi
docker compose down
```

## Hujjatlar

Texnik hujjatlar [`telegram_userbot/docs/`](telegram_userbot/docs/) papkasida:

| Fayl | Mazmuni | Manba |
|---|---|---|
| [`ARXITEKTURA.md`](telegram_userbot/docs/ARXITEKTURA.md) | qatlamlar, portlar, oqim | qo'lda |
| [`QOLLANMA.md`](telegram_userbot/docs/QOLLANMA.md) | o'rnatish, buyruqlar, muammolar | qo'lda |
| [`API.md`](telegram_userbot/docs/API.md) | REST yo'llari va modellari | OpenAPI sxemasi |
| [`MODULLAR.md`](telegram_userbot/docs/MODULLAR.md) | modul, sinf va funksiyalar | docstring'lar |
| [`BAZA.md`](telegram_userbot/docs/BAZA.md) | sxema, migratsiya, tranzaksiya | qo'lda |
| [`HODISALAR.md`](telegram_userbot/docs/HODISALAR.md) | hodisa turlari, shina, ishlovchilar | qo'lda |
| [`KONTEYNER.md`](telegram_userbot/docs/KONTEYNER.md) | obraz, compose, volume, healthcheck | qo'lda |
| [`SINOVLAR.md`](telegram_userbot/docs/SINOVLAR.md) | birlik/integratsion testlar, qamrov | qo'lda |
| [`CI.md`](telegram_userbot/docs/CI.md) | workflow, qadamlar, lokal tekshiruv | qo'lda |
| [`AUTENTIFIKATSIYA.md`](telegram_userbot/docs/AUTENTIFIKATSIYA.md) | API kalitlari, rollar, 401/403 | qo'lda |
| [`MONITORING.md`](telegram_userbot/docs/MONITORING.md) | jurnal, metrika, Prometheus, /metrics | qo'lda |
| [`NATIJALAR.md`](telegram_userbot/docs/NATIJALAR.md) | yakuniy natijalar va tahlil | qo'lda |
| [`openapi.json`](telegram_userbot/docs/openapi.json) | mashina o'qiydigan shartnoma | OpenAPI sxemasi |

Yasaladigan hujjatlar qo'lda tahrirlanmaydi:

```bash
cd telegram_userbot
python scripts/gen_docs.py           # docs/ ni yangilaydi
python scripts/gen_docs.py --check   # koddan orqada qolganmi (CI uchun)
```

Batafsil: [`telegram_userbot/bot.py`](telegram_userbot/bot.py) faylidagi izohlar.

> ⚠️ Shaxsiy akkauntni avtomatlashtirish Telegram qoidalariga zid bo'lishi mumkin — ommaviy xabar yuborish uchun ishlatmang.
