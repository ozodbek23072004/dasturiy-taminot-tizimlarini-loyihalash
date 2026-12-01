# Laboratoriya ishlari rejasi — L1 … L5

Bu fayl qo'lda yozilgan ish rejasi: nima qilish kerak, qaysi buyruqni terish kerak va
qaysi joyda skrinshot olish kerak. Skrinshotlarni keyin o'zim qo'yib chiqaman, shuning
uchun har bir qadamda `[SKRINSHOT ...]` degan belgi qoldirilgan — o'sha joyga rasm tushadi.

Loyiha: **Telegram AI Userbot** (`telegram_userbot/bot.py`).
Barcha laboratoriya ishlari shu loyiha ustida boradi, «Talabalar hisobi» kabi sun'iy
misol emas. Sababi oddiy — himoyada «nega bu qaror qabul qilindi?» deb so'rashsa,
javob haqiqiy loyihadan chiqadi va gap chalg'imaydi.

---

## Umumiy holat

| L | Mavzu | Hisobot | Skrinshot kerakmi |
|---|---|---|---|
| L1 | Versiyalarni boshqarish, jamoa bilan ishlash | bor | ha |
| L2 | Boshlang'ich dasturiy tuzilma | bor | ha |
| L3 | Toza va oltiyoqlama arxitektura | bor | ha |
| L4 | Predmet sohasi obyektlari, xizmatlar, interfeyslar | bor | ha |
| L5 | Bog'liqliklar va loyihalash andozalari | bor | ha |
| L6 | REST API | bor | ha |
| L7 | Texnik hujjatlar | bor | ha |
| L8 | Ma'lumotlar bazasi, migratsiya, tranzaksiya | bor | ha |
| L9–L15 | pastdagi ro'yxatga qarang | yo'q | ha |

L1–L5 hozirgi hisobotlarda «Talabalar hisobi» misolida yozilgan. Reja bo'yicha ularni
userbot loyihasiga moslab qayta yozamiz — mazmun o'sha, faqat misol va skrinshotlar
o'zimizning kod bilan bo'ladi.

---

# L1. Versiyalarni boshqarish va jamoa bilan ishlash

**Maqsad:** Git bilan ishlashni ko'rsatish — repozitoriy yaratish, commit, shoxlar,
Pull Request, konflikt hal qilish va teg qo'yish.

### Nima qilamiz

1. Git o'rnatilganini tekshiramiz va o'z nomimizni sozlaymiz.

   ```bash
   git --version
   git config --global user.name "Ozodbek ..."
   git config --global user.email "pochta@example.com"
   git config --list
   ```

2. Loyiha papkasida repozitoriy bor, shuning uchun `git init` ni qaytadan emas,
   holatni ko'rsatamiz. Bo'sh papkadan boshlash kerak bo'lsa `git init` qilamiz.

   ```bash
   git status
   git log --oneline
   ```

3. `.gitignore` ni tekshiramiz — maxfiy fayllar commitga tushmasligi kerak.
   Ichida `.env`, `.venv/`, `__pycache__/`, `*.session`, `bot.log` bo'lishi shart.

   ```bash
   cat .gitignore
   git check-ignore -v telegram_userbot/.env
   ```

4. GitHub'da repozitoriy yaratamiz va masofaviy manzilni ulaymiz.

   ```bash
   git remote add origin https://github.com/<login>/<repo>.git
   git branch -M main
   git push -u origin main
   ```

5. Shoxlar strategiyasini ko'rsatamiz: `main` — barqaror, `develop` — integratsiya,
   `feature/*` — bitta vazifa uchun.

   ```bash
   git checkout -b develop
   git push -u origin develop
   git checkout -b feature/l1-readme
   ```

6. Kichik o'zgarish qilib, mazmunli izoh bilan commit qilamiz (commit message
   ingliz tilida, qisqa: `feat: add lab plan`, `docs: update readme`).

7. GitHub'da Pull Request ochamiz, `develop` ga merge qilamiz.

8. **Ataylab konflikt yaratamiz** — buni ko'rsatmasa L1 to'liq bo'lmaydi. Ikki shoxda
   bitta qatorni turlicha o'zgartirib, merge qilamiz, konfliktni qo'lda hal qilamiz.

9. Teg qo'yamiz:

   ```bash
   git tag -a v1.0.0 -m "birinchi barqaror versiya"
   git push origin v1.0.0
   ```

### Skrinshotlar

- `[SKRINSHOT 1.1]` — `git --version` va `git config --list` chiqishi (bitta terminal oynasida)
- `[SKRINSHOT 1.2]` — `git status` (toza holat) va `git log --oneline`
- `[SKRINSHOT 1.3]` — `.gitignore` fayli ochiq holda, yonida `git check-ignore` natijasi
- `[SKRINSHOT 1.4]` — GitHub'da repozitoriy sahifasi (fayllar ro'yxati ko'rinsin)
- `[SKRINSHOT 1.5]` — shoxlar ro'yxati: `git branch -a`
- `[SKRINSHOT 1.6]` — GitHub'dagi Pull Request sahifasi (Files changed bo'limi)
- `[SKRINSHOT 1.7]` — konfliktli fayl VS Code'da (`<<<<<<< HEAD` belgilari ko'rinsin)
- `[SKRINSHOT 1.8]` — konflikt hal qilingandan keyingi `git log --graph --oneline --all`
- `[SKRINSHOT 1.9]` — `git tag` ro'yxati

### Himoyada so'rashlari mumkin

- *Merge va rebase farqi nima?* — merge tarixni saqlaydi, rebase commitlarni yangi
  asosga ko'chiradi va tarixni to'g'rilaydi; jamoa shoxida rebase qilish xavfli.
- *Nega `.env` commit qilinmaydi?* — ichida API kalit va session bor, ochiq repozitoriyga
  tushsa xavfsizlik buziladi.
- *PR nima uchun kerak?* — kod boshqasining ko'zidan o'tadi, xato asosiy shoxga tushmaydi.

---

# L2. Boshlang'ich dasturiy tuzilma

**Maqsad:** bitta katta `bot.py` faylini mantiqiy modullarga bo'lish va ishga tushadigan
boshlang'ich tuzilma yaratish.

### Nima qilamiz

1. Hozirgi holatni ko'rsatamiz — hammasi bitta faylda, 548 qator:

   ```bash
   wc -l telegram_userbot/bot.py
   ```

2. Yangi tuzilma chizamiz (qog'ozda yoki draw.io'da ham bo'ladi):

   ```text
   telegram_userbot/
   ├── app/
   │   ├── __init__.py
   │   ├── main.py              # ishga tushirish nuqtasi
   │   ├── config.py            # .env dan sozlamalarni o'qish
   │   ├── core/
   │   │   ├── __init__.py
   │   │   ├── limits.py        # MAX_RPM, MAX_RPH, FloodWait
   │   │   └── memory.py        # suhbat tarixi
   │   ├── services/
   │   │   ├── __init__.py
   │   │   ├── ai.py            # AI provayder bilan ishlash
   │   │   └── telegram.py      # Telethon mijozini boshqarish
   │   └── utils/
   │       ├── __init__.py
   │       └── text.py          # split_reply, strip_formatting
   ├── tests/
   │   └── test_text.py
   ├── requirements.txt
   ├── .env.example
   └── README.md
   ```

3. Papkalarni yaratamiz va `__init__.py` fayllarini qo'shamiz (bo'sh bo'lsa ham).

   ```bash
   mkdir -p app/{core,services,utils} tests
   touch app/__init__.py app/core/__init__.py app/services/__init__.py app/utils/__init__.py
   ```

4. Funksiyalarni ko'chira boshlaymiz — eng osonidan: `split_reply`, `strip_formatting`
   `app/utils/text.py` ga, `_env_int`, `_env_float` `app/config.py` ga.

5. `app/main.py` da eng kam ishlaydigan skelet yozamiz: sozlamalarni o'qiydi, log
   sozlaydi va «userbot ishga tayyor» deb chiqaradi. Telegram'ga ulanishni keyingi
   laboratoriyaga qoldiramiz — bu labda tuzilma muhim.

6. Ishlashini tekshiramiz:

   ```bash
   python -m app.main
   python -m pytest -q
   ```

7. `README.md` ni yangilaymiz: loyiha nima qiladi, qanday o'rnatiladi, qanday ishga
   tushiriladi.

### Skrinshotlar

- `[SKRINSHOT 2.1]` — `wc -l bot.py` (eski holat, bitta fayl)
- `[SKRINSHOT 2.2]` — chizilgan tuzilma sxemasi
- `[SKRINSHOT 2.3]` — VS Code'da papka daraxti (chap panel to'liq ko'rinsin)
- `[SKRINSHOT 2.4]` — `tree -L 3` yoki `find . -type f -name "*.py"` chiqishi
- `[SKRINSHOT 2.5]` — `python -m app.main` muvaffaqiyatli ishga tushgani
- `[SKRINSHOT 2.6]` — `pytest` natijasi
- `[SKRINSHOT 2.7]` — README.md GitHub'da chiroyli ko'rinishi

### Himoyada so'rashlari mumkin

- *Nega hammasini bitta faylda qoldirmadik?* — o'qish, testlash va ikki kishi bir vaqtda
  ishlashi qiyin bo'ladi, konflikt ko'payadi.
- *`__init__.py` nima uchun kerak?* — papkani Python paketi deb tanitadi, import ishlaydi.

---

# L3. Toza va oltiyoqlama arxitektura

**Maqsad:** biznes mantiqni Telegram va OpenAI'dan ajratish. Bu laboratoriya eng muhimi —
keyingi L4 va L5 shu poydevorga tayanadi.

### Nima qilamiz

1. Qatlamlarni ajratamiz:

   ```text
   app/
   ├── domain/          # hech kimga bog'lanmagan: ChatMessage, Reply, UserProfile
   ├── usecases/        # GenerateReply, ShouldReply, BuildHistory
   ├── ports/           # AIProvider, MessageSender, HistoryStore, StateStore
   ├── adapters/        # OpenAIAdapter, TelethonAdapter, JsonStateStore
   └── infrastructure/  # config, logging, container
   ```

2. `domain/` da oddiy dataclass'lar yozamiz, ichida `telethon` yoki `openai` importi
   **bo'lmasligi** kerak.

3. `ports/` da `Protocol` yoki `ABC` bilan shartnomalar yozamiz:

   ```python
   class AIProvider(Protocol):
       async def reply(self, history: list[ChatMessage]) -> str: ...

   class MessageSender(Protocol):
       async def send(self, chat_id: int, text: str) -> None: ...
   ```

4. `usecases/` da `GenerateReply` yozamiz — u faqat portlarni biladi, Telegram'ni emas.

5. `adapters/` da haqiqiy texnologiyalarni ulaymiz: `OpenAIAdapter`, `TelethonAdapter`.

6. **Bog'liqlik yo'nalishini isbotlaymiz** — bu eng chiroyli skrinshot bo'ladi:

   ```bash
   grep -r "telethon\|openai" app/domain app/usecases   # natija bo'sh chiqishi kerak
   ```

7. Use case'ni soxta adapter bilan testda ishga tushiramiz — Telegram ham, internet ham
   kerak emas:

   ```bash
   python -m pytest tests/test_generate_reply.py -v
   ```

8. Arxitektura sxemasini chizamiz (doiralar: Entities → Use Cases → Adapters → Frameworks).

### Skrinshotlar

- `[SKRINSHOT 3.1]` — `app/` papkasining qatlamlari (VS Code daraxti)
- `[SKRINSHOT 3.2]` — chizilgan arxitektura sxemasi (doiraviy yoki qatlamli)
- `[SKRINSHOT 3.3]` — `ports/` fayli: interfeyslar kodi
- `[SKRINSHOT 3.4]` — `usecases/generate_reply.py` kodi
- `[SKRINSHOT 3.5]` — `grep` natijasi bo'sh chiqqani (ya'ni yadro texnologiyani bilmaydi)
- `[SKRINSHOT 3.6]` — soxta adapter bilan test muvaffaqiyatli o'tgani

### Himoyada so'rashlari mumkin

- *Nega yadro Telegram'ni bilmasligi kerak?* — Telegram'ni boshqa kanalga (WhatsApp, web)
  almashtirsak, biznes mantiq o'zgarmaydi; test ham osonlashadi.
- *Port va adapter farqi?* — port — shartnoma (interfeys), adapter — o'sha shartnomani
  bajaruvchi aniq texnologiya.

---

# L4. Predmet sohasi obyektlari, xizmatlari va interfeyslari

**Maqsad:** userbot predmet sohasidagi obyektlarni aniqlash, ular ustida ishlaydigan
xizmatlarni yozish va foydalanuvchiga ko'rinadigan interfeys qilish.

### Nima qilamiz

1. Predmet sohasi obyektlarini yozamiz (`domain/`):

   | Obyekt | Atributlar |
   |---|---|
   | `ChatMessage` | `chat_id`, `sender_id`, `text`, `is_incoming`, `timestamp` |
   | `UserProfile` | `user_id`, `name`, `language`, `is_contact` |
   | `ReplyPlan` | `parts: list[str]`, `typing_seconds` |
   | `RateState` | `minute_count`, `hour_count`, `window_start` |

2. Har bir obyektga validatsiya qo'shamiz: bo'sh matn, juda uzun matn, `chat_id <= 0`
   kabi holatlar xato qaytarishi kerak (`ValueError` yoki o'z xato klassi).

3. Xizmatlarni yozamiz:

   - `ReplyService` — javobni tayyorlaydi va bo'laklarga bo'ladi
   - `MemoryService` — oxirgi N ta xabarni saqlaydi, 6 soatdan keyin tozalaydi
   - `RateLimiter` — daqiqa/soat limitini tekshiradi
   - `DebounceService` — ketma-ket xabarlarni birlashtiradi

4. Interfeys qilamiz. Eng oson va ko'rsatishga qulayi — **konsol demo**:
   `python -m demo.cli` ishga tushadi, savol yozasiz, javob chiqadi. Telegram shart emas.
   (Xohlasa keyin shu xizmatlar ustiga FastAPI yoki Tkinter qo'yish mumkin, lekin
   L4 uchun konsol yetadi.)

5. Uchta holatni albatta ko'rsatamiz: normal savol, bo'sh matn (validatsiya xatosi),
   limitdan oshgan holat.

### Skrinshotlar

- `[SKRINSHOT 4.1]` — obyektlar jadvali (hisobotdagi jadval yoki kod)
- `[SKRINSHOT 4.2]` — `domain/models.py` kodi (validatsiya bilan)
- `[SKRINSHOT 4.3]` — xizmatlar ro'yxati va `services.py` kodi
- `[SKRINSHOT 4.4]` — konsol demo: savol-javob ishlayotgani
- `[SKRINSHOT 4.5]` — bo'sh matn kiritilganda chiqadigan xato
- `[SKRINSHOT 4.6]` — limitga yetganda chiqadigan xabar

### Himoyada so'rashlari mumkin

- *Nega interfeysni xizmatdan ajratdik?* — bir xil xizmatni konsol, REST yoki Telegram
  orqali ishlatish mumkin, mantiq takrorlanmaydi.
- *Validatsiya qayerda bo'lishi kerak?* — obyekt yaratilishida (domain), interfeysda emas.

---

# L5. Bog'liqliklar va loyihalash andozalari

**Maqsad:** qattiq bog'langan kodni DI va andozalar bilan yumshatish.

### Nima qilamiz

1. **Boshlang'ich holatni ko'rsatamiz** — xizmat ichida obyekt o'zi yaratilgan
   (testlash qiyin). Buni «oldin» skrinshoti sifatida saqlaymiz.

   ```python
   class ReplyService:
       def __init__(self):
           self.ai = OpenAIAdapter()      # qattiq bog'langan
   ```

2. **Dependency Injection** ga o'tkazamiz — bog'liqlik tashqaridan uzatiladi:

   ```python
   class ReplyService:
       def __init__(self, ai: AIProvider, memory: HistoryStore):
           self.ai = ai
           self.memory = memory
   ```

3. **Andozalarni qo'llaymiz** (har biriga bitta aniq joy):

   - **Factory** — `AIProviderFactory`: kalitlar tugasa keyingi provayderga o'tadi
   - **Strategy** — `SplitStrategy`: qisqa / o'rta / uzun javobni turlicha bo'laklash
   - **Repository** — `HistoryRepository`: xotiradagi va fayldagi saqlashni bir xil interfeys
   - **Singleton (ehtiyotkorlik bilan)** — `Config` bir marta o'qiladi

4. `container.py` yozamiz — barcha bog'liqliklar bitta joyda yig'iladi:

   ```python
   def build_reply_service() -> ReplyService:
       return ReplyService(ai=build_ai(), memory=build_memory())
   ```

5. Testda soxta provayder bilan ishlashini isbotlaymiz — bir qator kod o'zgaradi,
   qolgani tegmaydi:

   ```bash
   pytest tests/test_di.py -v
   ```

6. Oldin/keyin holatni yonma-yon qo'yamiz — hisobotda farq yaqqol ko'rinadi.

### Skrinshotlar

- `[SKRINSHOT 5.1]` — «oldin»: qattiq bog'langan kod
- `[SKRINSHOT 5.2]` — «keyin»: konstruktor orqali uzatilgan bog'liqlik
- `[SKRINSHOT 5.3]` — `factory.py` kodi
- `[SKRINSHOT 5.4]` — `strategies.py` kodi
- `[SKRINSHOT 5.5]` — `repositories.py` kodi
- `[SKRINSHOT 5.6]` — `container.py` (bog'liqliklar yig'ilgan joy)
- `[SKRINSHOT 5.7]` — soxta provayder bilan test natijasi

### Himoyada so'rashlari mumkin

- *DI nima foyda beradi?* — testda soxta obyekt berish mumkin, kodni o'zgartirmasdan
  provayderni almashtirish mumkin.
- *Qaysi holatda Singleton yomon?* — global holat paydo bo'lsa, testlar bir-biriga ta'sir
  qiladi; shuning uchun faqat config uchun ishlatdik.

---

## Skrinshot olish bo'yicha kichik maslahat

- Terminal oynasini kattalashtirib oling, shrift 14–16 pt bo'lsin — kichik yozuv
  hisobotda o'qilmaydi.
- Fon qorong'i bo'lsa ham, oq bo'lsa ham bo'ladi — muhimi butun hisobotda bir xil bo'lsin.
- Fayl nomini tartib bilan saqlang: `L1_01_git_version.png`, `L1_02_git_log.png`.
  Keyin Word'ga qo'yishda adashtirmaysiz.
- Skrinshotda **nima qilayotganingiz ko'rinsin**: faqat natija emas, buyruqning o'zi ham
  ko'rinsin. Masalan `git log` ning chiqishi bilan birga tepada terilgan buyruq turishi
  kerak.
- Maxfiy narsalarni (`.env`, API kalit, telefon raqam, session) skrinshotga tushirmang —
  kerak bo'lsa o'sha qatorni yopib qo'ying.

---

## Keyingi laboratoriyalar (qisqa ko'rinish)

- **L6** — FastAPI'da REST API: `/messages`, `/chats`, `/health` endpointlari, Swagger.
- **L7** — shu API uchun OpenAPI hujjati va qo'lda yozilgan texnik tavsif.
- **L8** — SQLite + SQLAlchemy: `chats`, `messages`, `settings` jadvallari, migratsiya,
  tranzaksiya misoli.
- **L9** — hodisaga asoslangan qism: xabar keldi → navbat → ishlov berish (event bus).
- **L10** — Dockerfile va `docker-compose.yml`, `.env` orqali sozlash.
- **L11** — pytest: unit testlar (domain, xizmatlar) + integratsion test (API).
- **L12** — GitHub Actions: har push'da test va lint ishga tushishi.
- **L13** — autentifikatsiya: egasi uchun token, `.ai off` buyrug'ini faqat egasi bajarishi.
- **L14** — logging, metrikalar (`/metrics`), xatolarni kuzatish.
- **L15** — hammasini birlashtirib yakuniy sinov va natijalar tahlili.

---

## Ish tartibi (o'zim uchun eslatma)

1. L1 dan boshlaymiz — repozitoriy, shoxlar, skrinshotlar. Taxminan 1.5–2 soat.
2. L2 — `bot.py` ni bo'laklarga ajratamiz. Bu yerda kod ko'p o'zgaradi, shuning uchun
   alohida shoxda (`feature/l2-structure`) qilamiz.
3. L3 — qatlamlarni ajratamiz. L2 dagi tuzilma ustiga quriladi, poydevorni buzmaymiz.
4. L4 — obyekt va xizmatlar, konsol demo.
5. L5 — DI va andozalar, testlar.
6. Har labdan keyin commit + skrinshotlar papkaga. Oxirida hisobotni yig'amiz.
