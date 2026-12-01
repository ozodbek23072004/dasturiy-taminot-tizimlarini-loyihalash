# Dasturiy ta'minot tizimlarini loyihalash

Amaliy laboratoriya ishlari to'plami va ulardan biri sifatida yozilgan amaliy loyiha — **Telegram AI Userbot**.

## Papka tuzilmasi

```text
.
├── README.md                  # ushbu fayl
├── REJA_L1_L5.md              # L1–L5 uchun batafsil ish rejasi (skrinshot joylari bilan)
├── Pasted image.png           # laboratoriya mashg'ulotlari jadvali (L1–L15)
├── laboratoriya_ishlari/      # laboratoriya hisobotlari (docx)
│   ├── Laboratoriya_ishi_1_Git_GitHub.docx
│   ├── Laboratoriya_ishi_2_Boshlangich_tuzilma.docx
│   ├── Laboratoriya_ishi_3_Toza_oltiyoqlama_arxitektura.docx
│   ├── Laboratoriya_ishi_4_Predmet_sohasi_obyektlari.docx
│   ├── Laboratoriya_ishi_5_Bogliqliklar_va_andozalar.docx
│   ├── Laboratoriya_ishi_6_REST_API.docx
│   ├── Laboratoriya_ishi_7_Texnik_hujjatlar.docx
│   └── Laboratoriya_ishi_8_Malumotlar_bazasi.docx
└── telegram_userbot/          # amaliy loyiha (Telethon + OpenAI)
    ├── bot.py
    ├── requirements.txt
    ├── .env.example
    └── .gitignore
```

## Laboratoriya ishlari

Jadval (`Pasted image.png`) bo'yicha mashg'ulotlar L1–L15 ni tashkil qiladi, har biri 2 soat. `laboratoriya_ishlari/` papkasida hozircha L1–L8 hisobotlari mavjud. L1–L5 bo'yicha qadam-baqadam reja va skrinshot joylari [`REJA_L1_L5.md`](REJA_L1_L5.md) faylida:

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
| L9 | Hodisaga asoslangan modul va xabar almashinuv mexanizmi | ⬜ |
| L10 | Konteynerlashtirish asosida loyihalash muhitini shakllantirish | ⬜ |
| L11 | Tizimni birlik va integratsion sinovlardan o'tkazish | ⬜ |
| L12 | Uzluksiz integratsiyalash va avtomatlashtirilgan sinov jarayoni | ⬜ |
| L13 | Foydalanuvchini autentifikatsiyalash va vakolatlarni boshqarish | ⬜ |
| L14 | Jurnal yuritish, ko'rsatkichlarni yig'ish va monitoring | ⬜ |
| L15 | Kompleks integratsiyalash, sinovdan o'tkazish va natijalar tahlili | ⬜ |

## Amaliy loyiha: Telegram AI Userbot

Shaxsiy Telegram akkauntga (MTProto) ulanib, **faqat kiruvchi shaxsiy xabarlarga** AI orqali javob beradi. Guruhlar, kanallar, botlar va tizim xabarlari e'tiborsiz qoldiriladi.

**Imkoniyatlar**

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

```bash
cd telegram_userbot
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # API_ID, API_HASH, AI_API_KEY ni to'ldiring
python bot.py             # birinchi ishga tushishda telefon raqami + kod so'raydi
```

Batafsil: [`telegram_userbot/bot.py`](telegram_userbot/bot.py) faylidagi izohlar.

## Skrinshotlar

Hisobotlar uchun skrinshotlar quyidagi tartibda nomlanadi, shunda ularni Word hujjatiga
qo'yishda adashtirmaysiz:

```text
L1_01_git_version.png
L1_02_git_log.png
L2_01_loyiha_tuzilmasi.png
...
```

Har bir skrinshotda faqat natija emas, terilgan buyruqning o'zi ham ko'rinishi kerak.
Maxfiy ma'lumotlar (`.env`, API kalit, telefon raqam, sessiya fayli) skrinshotga
tushmasligi lozim.

> ⚠️ Shaxsiy akkauntni avtomatlashtirish Telegram qoidalariga zid bo'lishi mumkin — ommaviy xabar yuborish uchun ishlatmang.
