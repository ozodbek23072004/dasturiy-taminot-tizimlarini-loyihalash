<!-- Bu fayl qo'lda yozilmagan: python scripts/gen_docs.py -->

# Modullar va interfeyslar

Har bir modulning vazifasi va ommaviy interfeyslari. Tavsiflar to'g'ridan-to'g'ri koddagi docstring'lardan olinadi, shuning uchun hujjat bilan kod bir xil manbadan chiqadi.

## `app/__init__.py`

Telegram AI Userbot — dasturiy modullar to'plami.

## `app/adapters/__init__.py`

Adapterlar — portlarning haqiqiy bajarilishi.

## `app/adapters/demo_ai.py`

Tarmoqsiz AI — demo, test va kalitsiz sinov uchun.

| Sinf | Vazifasi |
|---|---|
| `DemoAI` | Kalit so'z bo'yicha tayyor javob qaytaradi. |

**`DemoAI` metodlari**

| Metod | Vazifasi |
|---|---|
| `complete()` | Kalit so'z bo'yicha tayyor javob qaytaradi. |

## `app/adapters/json_history.py`

Suhbat tarixi adapteri — faylda (JSON) saqlanadi.

| Sinf | Vazifasi |
|---|---|
| `JsonHistory` | Foydalanuvchi → oxirgi xabarlar, `history.json` faylida. |

**`JsonHistory` metodlari**

| Metod | Vazifasi |
|---|---|
| `get()` | Chat tarixini qaytaradi (oxirgi `size` ta xabar). |
| `append()` | Suhbatga savol va javobni qo'shib, faylga yozadi. |
| `clear()` | Chat tarixini o'chiradi. |
| `chats()` | Tarixi bor chatlar ro'yxati. |
| `cleanup()` | TTL dan eski suhbatlarni o'chiradi, tozalanganlar sonini qaytaradi. |

## `app/adapters/json_state.py`

Holat adapteri — `state.json` fayli.

| Sinf | Vazifasi |
|---|---|
| `JsonStateStore` | BotState ni JSON faylga saqlaydi. |

**`JsonStateStore` metodlari**

| Metod | Vazifasi |
|---|---|
| `load()` | Fayldan holatni o'qiydi; fayl bo'lmasa — boshlang'ich holat. |
| `save()` | Holatni faylga yozadi. |

## `app/adapters/memory_history.py`

Suhbat tarixi adapteri — xotirada (RAM) saqlanadi.

| Sinf | Vazifasi |
|---|---|
| `MemoryHistory` | Foydalanuvchi → oxirgi xabarlar ro'yxati. |

**`MemoryHistory` metodlari**

| Metod | Vazifasi |
|---|---|
| `get()` | Chat tarixini qaytaradi (oxirgi `size` ta xabar). |
| `append()` | Suhbatga savol va javobni qo'shadi. |
| `clear()` | Chat tarixini o'chiradi. |
| `chats()` | Tarixi bor chatlar ro'yxati. |
| `cleanup()` | TTL dan eski suhbatlarni o'chiradi, tozalanganlar sonini qaytaradi. |

## `app/adapters/openai_provider.py`

AI provayder adapteri (OpenAI-mos HTTP API).

| Sinf | Vazifasi |
|---|---|
| `OpenAIProvider` | AIProvider portining OpenAI-mos provayder bilan bajarilishi. |

**`OpenAIProvider` metodlari**

| Metod | Vazifasi |
|---|---|
| `complete()` | AI javobi. Kvota/avtorizatsiya xatosida keyingi kalitga o'tadi. |
| `key_count()` | Ishlatilayotgan kalitlar soni. |

| Funksiya | Vazifasi |
|---|---|
| `def build_system_prompt(name, tz_name)` | Tizim ko'rsatmasi: bot emas, oddiy odam bo'lib yozish qoidalari. |

## `app/adapters/outbox.py`

Yuborilgan xabarlarni yig'ib boruvchi sender.

| Sinf | Vazifasi |
|---|---|
| `SentMessage` | Yuborilgan xabar yozuvi. |
| `OutboxSender` | Xabarlarni `sent` ro'yxatiga yozadi. |

**`OutboxSender` metodlari**

| Metod | Vazifasi |
|---|---|
| `typing()` | «Yozmoqda...» chaqiruvini qayd etadi. |
| `send()` | Xabarni ro'yxatga qo'shadi va `True` qaytaradi. |
| `mark_read()` | O'qilgan chatni qayd etadi. |
| `clear()` | To'plangan yozuvlarni tozalaydi. |

## `app/adapters/sqlite_history.py`

Suhbat tarixi adapteri — SQLite bazasida.

| Sinf | Vazifasi |
|---|---|
| `SqliteHistory` | Foydalanuvchi → oxirgi xabarlar, SQLite jadvalida. |

**`SqliteHistory` metodlari**

| Metod | Vazifasi |
|---|---|
| `transaction()` | Bir nechta amalni bitta tranzaksiyaga yig'adi. |
| `get()` | Chat tarixini qaytaradi (oxirgi `size` ta xabar). |
| `append()` | Suhbatga savol va javobni bitta tranzaksiyada qo'shadi. |
| `clear()` | Chat tarixini o'chiradi (xabarlar CASCADE bilan birga ketadi). |
| `chats()` | Tarixi bor chatlar ro'yxati. |
| `cleanup()` | TTL dan eski suhbatlarni o'chiradi, tozalanganlar sonini qaytaradi. |
| `message_count()` | Chatdagi xabarlar soni (bazadan, oynadan qat'i nazar). |
| `import_messages()` | Ko'p xabarni bitta tranzaksiyada yozadi (JSON dan ko'chirish uchun). |
| `close()` | Ulanishni yopadi. |

## `app/adapters/telethon_sender.py`

Telegram adapteri (Telethon).

| Sinf | Vazifasi |
|---|---|
| `TelethonSender` | MessageSender portining Telethon orqali bajarilishi. |

**`TelethonSender` metodlari**

| Metod | Vazifasi |
|---|---|
| `typing()` | Qisqa o'qish pauzasi + «yozmoqda...» holati. |
| `send()` | FloodWait bo'lsa kutib qayta yuboradi (3 martagacha). |
| `mark_read()` | Chatdagi xabarlarni o'qilgan deb belgilaydi. |

## `app/api/__init__.py`

REST API paketi.

## `app/api/__main__.py`

`python -m app.api` — API serverni ishga tushirish.

| Funksiya | Vazifasi |
|---|---|
| `def main()` | Serverni ishga tushiradi. |

## `app/api/app.py`

REST API ilovasi — uchinchi interfeys.

| Funksiya | Vazifasi |
|---|---|
| `def create_app(settings)` | Ilovani yasaydi; testda o'z `Settings` ni berish mumkin. |

## `app/api/auth.py`

API kalitlari orqali autentifikatsiya va vakolatlarni tekshirish.

| Sinf | Vazifasi |
|---|---|
| `Role` | Foydalanuvchi roli va uning huquqlari. |

**`Role` metodlari**

| Metod | Vazifasi |
|---|---|
| `level()` | Rolning darajasi: kattasi ko'proq huquqqa ega. |

| Funksiya | Vazifasi |
|---|---|
| `def resolve_role(keys, api_key)` | Kalitga mos rolni qaytaradi; kalit yo'q yoki notanish bo'lsa `None`. |
| `def require_role(required)` | Berilgan roldan past bo'lmagan foydalanuvchini talab qiluvchi bog'liqlik. |

## `app/api/routes.py`

REST yo'llari — yadro ustidagi yupqa qatlam.

| Funksiya | Vazifasi |
|---|---|
| `def get_container(request)` | Joriy ilovadagi konteyner (bog'liqliklar bir marta yasaladi). |
| `def health(request)` | Bot ishlayaptimi, qaysi provayder va model bilan. |
| `def metrics(request)` | Ko'rsatkichlarni Prometheus matn formatida qaytaradi (scrape uchun). |
| `def whoami(request, role)` | Kalit qaysi rolga ega ekanini qaytaradi. |
| `def list_chats(request)` | Tarixi bor chatlar va ulardagi xabarlar soni. |
| `def chat_messages(chat_id, request)` | Shu chat uchun saqlangan oxirgi xabarlar. |
| `async def create_message(chat_id, payload, request)` | Xabarni qabul qiladi, AI javobini tayyorlaydi va bo'laklab yuboradi. |
| `def clear_chat(chat_id, request)` | Shu chatning suhbat tarixini o'chiradi. |

## `app/api/schemas.py`

REST API uchun so'rov va javob modellari (Pydantic).

| Sinf | Vazifasi |
|---|---|
| `MessageIn` | Yangi xabar (savol) yuborish uchun so'rov. |
| `ReplyOut` | AI javobi va uning bo'laklari. |
| `MessageOut` | Tarixdagi bitta xabar. |
| `ChatSummary` | Chat haqida qisqa ma'lumot. |
| `ChatMessages` | Chat tarixi. |
| `HealthOut` | Xizmat holati. |
| `WhoAmI` | Joriy API kalitning roli va himoya holati. |

## `app/config.py`

Loyiha konfiguratsiyasi — Singleton andozasi.

| Sinf | Vazifasi |
|---|---|
| `Settings` | Dasturning barcha sozlamalari — bitta o'zgarmas obyektda. |

**`Settings` metodlari**

| Metod | Vazifasi |
|---|---|
| `from_env()` | `.env` dagi qiymatlardan sozlamalar yasaydi. |

| Funksiya | Vazifasi |
|---|---|
| `def env_int(key, default)` | Butun sonli qiymatni o'qiydi; xato bo'lsa — `default`. |
| `def env_float(key, default)` | Haqiqiy sonli qiymatni o'qiydi; xato bo'lsa — `default`. |
| `def env_bool(key, default)` | Mantiqiy qiymatni o'qiydi (`1/true/yes/on`). |
| `def env_list(key)` | Vergul bilan ajratilgan ro'yxatni o'qiydi. |
| `def env_pairs(key)` | `nom:qiymat` juftlarini vergul bilan ajratib o'qiydi (masalan API kalitlari). |
| `def get_settings()` | Sozlamalarning yagona nusxasi (Singleton). |
| `def setup_logging()` | Loggerni bir marta sozlaydi va qaytaradi. |

## `app/container.py`

Composition root — barcha qismlarni bir joyda yig'adi.

| Sinf | Vazifasi |
|---|---|
| `Container` | Tizimning barcha obyektlari va ularning bog'lanishlari. |

**`Container` metodlari**

| Metod | Vazifasi |
|---|---|
| `bind_user()` | Bot egasining ismi ma'lum bo'lgach tizim ko'rsatmasini tayyorlaydi. |
| `save_state()` | Holatni doimiy saqlash joyiga yozadi. |

## `app/db/__init__.py`

Ma'lumotlar bazasi qatlami — ulanish va sxema migratsiyalari.

## `app/db/connection.py`

SQLite ulanishi va tranzaksiya boshqaruvi.

| Funksiya | Vazifasi |
|---|---|
| `def connect(path)` | Bazaga ulanadi va kerakli PRAGMA'larni qo'llaydi. |
| `def transaction(conn)` | Bitta tranzaksiya: xato bo'lsa hammasi qaytariladi. |

## `app/db/migrations.py`

Sxema migratsiyalari.

| Funksiya | Vazifasi |
|---|---|
| `def schema_version(conn)` | Bazadagi joriy sxema versiyasi. |
| `def pending(conn)` | Hali bajarilmagan migratsiyalar ro'yxati. |
| `def migrate(conn)` | Kutilayotgan migratsiyalarni tartib bilan bajaradi. |

## `app/domain/__init__.py`

Predmet sohasi: obyektlar, qoidalar va matn bilan ishlash.

## `app/domain/errors.py`

Predmet sohasi xatolari.

| Sinf | Vazifasi |
|---|---|
| `DomainError` | Predmet sohasi qoidasi buzildi. |
| `InvalidChatError` | chat_id noto'g'ri (musbat butun son bo'lishi kerak). |
| `InvalidUserError` | Foydalanuvchi identifikatori yoki profili noto'g'ri. |
| `EmptyMessageError` | Xabar matni bo'sh — stiker, rasm yoki bo'sh satr. |
| `MessageTooLongError` | Xabar ruxsat etilgan uzunlikdan oshib ketdi. |

## `app/domain/events.py`

Domen hodisalari — tizimda sodir bo'lgan faktlar.

| Sinf | Vazifasi |
|---|---|
| `Event` | Barcha hodisalarning asosi: qachon sodir bo'lgani. |
| `MessageReceived` | Xabar qabul qilindi va javobga loyiq deb topildi. |
| `ReplyGenerated` | AI javobi tayyorlandi va bo'laklarga ajratildi. |
| `ReplyDelivered` | Javob yuborildi va tarixga yozildi. |
| `ReplySkipped` | Javob yuborilmadi — sababi bilan. |
| `HistoryCleared` | Chat suhbat xotirasi tozalandi. |

**`Event` metodlari**

| Metod | Vazifasi |
|---|---|
| `name()` | Hodisa nomi — sinf nomi bilan bir xil. |

## `app/domain/messages.py`

Predmet sohasining obyektlari.

| Sinf | Vazifasi |
|---|---|
| `ChatMessage` | Kelgan xabar (domain ko'rinishida, Telethon obyekti emas). |
| `BotState` | Doimiy saqlanadigan holat (`state.json`). |

**`ChatMessage` metodlari**

| Metod | Vazifasi |
|---|---|
| `truncated()` | Matnni ruxsat etilgan uzunlikkacha qisqartiradi. |

**`BotState` metodlari**

| Metod | Vazifasi |
|---|---|
| `is_active()` | Shu chatda AI yoqilganmi. |
| `set_enabled()` | Chat uchun AI'ni yoqadi yoki o'chiradi. |
| `toggle_chat()` | Chat holatini teskarisiga o'giradi. |

## `app/domain/rate_limit.py`

Anti-ban qoidasi: javob yuborish chastotasi.

| Sinf | Vazifasi |
|---|---|
| `RateState` | Limit holatining o'zgarmas surati. |
| `RateLimiter` | Daqiqa va soat uchun javob limitini saqlaydi. |

**`RateState` metodlari**

| Metod | Vazifasi |
|---|---|
| `remaining()` | Yana nechta javob yuborish mumkin — (daqiqa, soat). |

**`RateLimiter` metodlari**

| Metod | Vazifasi |
|---|---|
| `allow()` | Limit tugamagan bo'lsa True. |
| `record()` | Muvaffaqiyatli yuborilgan javobni qayd etadi. |
| `counts()` | Joriy daqiqa va soatdagi javoblar soni. |
| `state()` | Hisoblagichning hozirgi holati. |
| `reset()` | Hisoblagichlarni nolga qaytaradi. |

## `app/domain/reply.py`

Javob rejasi — yuboriladigan bo'laklar va yozish davomiyligi.

| Sinf | Vazifasi |
|---|---|
| `ReplyPlan` | Bitta javobning "rejasi": nechta bo'lak, qancha vaqt yozish. |

**`ReplyPlan` metodlari**

| Metod | Vazifasi |
|---|---|
| `is_empty()` | Rejada yuboriladigan bo'lak yo'qmi. |
| `part_count()` | Bo'laklar soni. |
| `total_chars()` | Barcha bo'laklardagi belgilar soni. |
| `total_typing_seconds()` | «Yozmoqda...» uchun jami vaqt. |
| `typing_for()` | Shu bo'lak uchun oldindan hisoblangan yozish vaqti. |

## `app/domain/splitting.py`

Javobni bo'laklash andozalari — Strategy.

| Sinf | Vazifasi |
|---|---|
| `SplitStrategy` | Javob matnini xabarlarga bo'lish shartnomasi. |
| `WholeReply` | Qisqa javob: har doim bitta xabar bo'lib ketadi. |
| `SmartSplit` | O'rta javob: gaplar bo'yicha, ko'pi bilan `max_parts` bo'lak. |
| `ParagraphSplit` | Uzun javob: avval paragraflar bo'yicha, keyin gaplar bo'yicha. |

**`SplitStrategy` metodlari**

| Metod | Vazifasi |
|---|---|
| `split()` | Matnni xabarlarga bo'ladi. |

**`WholeReply` metodlari**

| Metod | Vazifasi |
|---|---|
| `split()` | Matnni bitta bo'lak qilib qaytaradi. |

**`SmartSplit` metodlari**

| Metod | Vazifasi |
|---|---|
| `split()` | Gaplar bo'yicha, ko'pi bilan `max_parts` bo'lak. |

**`ParagraphSplit` metodlari**

| Metod | Vazifasi |
|---|---|
| `split()` | Avval paragraflar, keyin gaplar bo'yicha bo'ladi. |

## `app/domain/text.py`

Yadro matn qoidalari.

| Funksiya | Vazifasi |
|---|---|
| `def strip_formatting(text)` | AI'ga xos markdown belgilarini olib tashlaydi — odam bunday yozmaydi. |
| `def split_reply(text, max_parts, soft_limit)` | Uzun javobni insondek 1-3 ta qisqa xabarga bo'ladi. |

## `app/domain/users.py`

Foydalanuvchi profili — suhbatdosh haqidagi minimal ma'lumot.

| Sinf | Vazifasi |
|---|---|
| `UserProfile` | Suhbatdoshning profili (yadro ko'rinishida). |

**`UserProfile` metodlari**

| Metod | Vazifasi |
|---|---|
| `display_name()` | Ism bo'lmasa — neytral nom. |
| `is_known()` | Kontaktlar ro'yxatidagi tanish odam. |

## `app/events/__init__.py`

Hodisalar moduli — shina va tayyor ishlovchilar.

## `app/events/bus.py`

Hodisalar shinasi — bitta jarayon ichidagi publish/subscribe.

| Sinf | Vazifasi |
|---|---|
| `AsyncEventBus` | `EventBus` portining xotiradagi bajarilishi. |

**`AsyncEventBus` metodlari**

| Metod | Vazifasi |
|---|---|
| `subscribe()` | Ishlovchini hodisa turiga obuna qiladi. |
| `subscribers()` | Obunachilar soni (tur bo'yicha yoki jami). |
| `publish()` | Hodisani barcha mos ishlovchilarga yetkazadi. |

## `app/events/listeners.py`

Tayyor ishlovchilar — jurnal, statistika va yig'ish.

| Sinf | Vazifasi |
|---|---|
| `LogListener` | Har bir hodisani jurnalga yozadi va nomlarini eslab qoladi. |
| `StatsListener` | Hodisalar bo'yicha hisoblagich — monitoring uchun asos. |
| `CollectListener` | Hodisalarni ro'yxatga yig'adi — test va demolarda qulay. |

**`StatsListener` metodlari**

| Metod | Vazifasi |
|---|---|
| `total()` | Jami qabul qilingan hodisalar soni. |
| `snapshot()` | Hisoblagichlarning nusxasi (tartiblangan). |

**`CollectListener` metodlari**

| Metod | Vazifasi |
|---|---|
| `names()` | Yig'ilgan hodisalar nomlari. |

## `app/factories.py`

Obyekt yasash — Factory andozasi.

| Funksiya | Vazifasi |
|---|---|
| `def create_ai(name, settings)` | Nomi bo'yicha AI provayderini yasaydi. |
| `def build_ai(settings)` | Sozlamaga mos AI provayderini yasaydi. |
| `def build_history(settings)` | Sozlamaga mos tarix saqlash usulini yasaydi. |
| `def build_splitter(settings)` | Sozlamaga mos bo'laklash andozasini yasaydi. |
| `def build_state_store(settings, path)` | Holat saqlash joyini yasaydi (path berilmasa — STATE_FILE). |
| `def build_limiter(settings)` | Sozlamadagi limitlar bilan `RateLimiter` yasaydi. |
| `def build_sender(client)` | Mijoz berilsa — `TelethonSender`, aks holda `None`. |

## `app/handlers.py`

Telegram voqealari bilan ishlash (driving adapter).

| Funksiya | Vazifasi |
|---|---|
| `def register(client, container)` | Handlerlarni mijozga ulaydi. |
| `async def janitor(container)` | Eski suhbatlarni tozalaydi — xotira cheksiz o'smasin. |

## `app/main.py`

Ishga tushirish nuqtasi.

| Funksiya | Vazifasi |
|---|---|
| `def print_check()` | `--check` rejimi: qatlamlar va sozlamalar holatini ko'rsatadi. |
| `async def main()` | Telegram'ga ulanadi va uzilishgacha ishlaydi. |
| `def run()` | Buyruq qatorini o'qib, `--check` yoki botni ishga tushiradi. |

## `app/monitoring/__init__.py`

Monitoring paketi.

## `app/monitoring/logging.py`

Tuzilgan (JSON) log formati — mashina o'qishi uchun.

| Sinf | Vazifasi |
|---|---|
| `JsonFormatter` | Log yozuvini bitta qatorli JSON ga aylantiradi. |

**`JsonFormatter` metodlari**

| Metod | Vazifasi |
|---|---|
| `format()` | Yozuvni `time`, `level`, `logger`, `message` maydonlari bilan beradi. |

## `app/monitoring/metrics.py`

Ko'rsatkichlar registri va Prometheus formati.

| Sinf | Vazifasi |
|---|---|
| `Metrics` | Ko'rsatkichlar registri — hisoblagich, gauge va kuzatuvlar. |
| `MetricsListener` | Hodisalarni `userbot_events_total` hisoblagichiga aylantiradi. |

**`Metrics` metodlari**

| Metod | Vazifasi |
|---|---|
| `describe()` | Metrika uchun izoh (`# HELP`) yozadi. |
| `inc()` | Hisoblagichni `value` ga oshiradi. |
| `gauge()` | Gauge qiymatini o'rnatadi. |
| `observe()` | Kuzatuvni ro'yxatga qo'shadi (davomiylik, hajm va h.k.). |
| `counter_value()` | Bitta hisoblagichning qiymati. |
| `gauge_value()` | Bitta gauge'ning qiymati (bo'lmasa 0). |
| `snapshot()` | Barcha ko'rsatkichlarning nusxasi (test va JSON uchun). |
| `render()` | Barcha ko'rsatkichlarni Prometheus matn formatida qaytaradi. |

| Funksiya | Vazifasi |
|---|---|

## `app/monitoring/middleware.py`

So'rov jurnali va davomiylik ko'rsatkichi.

| Sinf | Vazifasi |
|---|---|
| `RequestLogMiddleware` | So'rovni o'lchaydi, jurnalga yozadi va ko'rsatkichni yangilaydi. |

**`RequestLogMiddleware` metodlari**

| Metod | Vazifasi |
|---|---|
| `dispatch()` | So'rovni bajaradi va natijani qayd etadi. |

## `app/ports/__init__.py`

Portlar — yadro tashqi dunyo bilan faqat shu shartnomalar orqali gaplashadi.

| Sinf | Vazifasi |
|---|---|
| `AIProvider` | Matn generatsiyasi xizmati. |
| `MessageSender` | Xabar yuborish xizmati (Telegram, konsol yoki test uchun soxta). |
| `HistoryStore` | Suhbat tarixini saqlash. |
| `StateStore` | `.ai on/off` holatini doimiy saqlash. |
| `EventBus` | Hodisalarni e'lon qilish va tinglash (publish/subscribe). |

**`AIProvider` metodlari**

| Metod | Vazifasi |
|---|---|
| `complete()` | Suhbat tarixiga asoslanib javob matnini qaytaradi. |

**`MessageSender` metodlari**

| Metod | Vazifasi |
|---|---|
| `typing()` | «yozmoqda...» holatini ko'rsatadi. |
| `send()` | Xabar yuboradi. Muvaffaqiyatli bo'lsa True. |
| `mark_read()` | Chatdagi xabarlarni o'qilgan deb belgilaydi. |

**`HistoryStore` metodlari**

| Metod | Vazifasi |
|---|---|
| `get()` | Chat tarixini qaytaradi. |
| `append()` | Suhbatga savol va javobni qo'shadi. |
| `clear()` | Chat tarixini o'chiradi. |
| `chats()` | Tarixi bor chatlar ro'yxati. |
| `cleanup()` | Muddati o'tgan suhbatlarni tozalaydi, sonini qaytaradi. |

**`StateStore` metodlari**

| Metod | Vazifasi |
|---|---|
| `load()` | Saqlangan holatni o'qiydi. |
| `save()` | Holatni saqlaydi. |

**`EventBus` metodlari**

| Metod | Vazifasi |
|---|---|
| `subscribe()` | Ishlovchini hodisa turiga obuna qiladi. |
| `publish()` | Hodisani barcha obunachilarga yetkazadi, sonini qaytaradi. |

## `app/usecases/__init__.py`

Use case'lar — dasturning "ssenariylari" va yordamchi xizmatlari.

## `app/usecases/debounce.py`

Debounce xizmati — ketma-ket kelgan xabarlarni birlashtirish.

| Sinf | Vazifasi |
|---|---|
| `DebounceBuffer` | Foydalanuvchi bo'yicha yig'ilgan matnlarni saqlaydi. |

**`DebounceBuffer` metodlari**

| Metod | Vazifasi |
|---|---|
| `add()` | Xabarni navbatga qo'shadi va oxirgi xabar deb belgilaydi. |
| `is_latest()` | Shu xabar hanuz oxirgi bo'lsa True (pauza tugagan). |
| `pop()` | Yig'ilgan matnlarni bitta satrga birlashtiradi va navbatni bo'shatadi. |
| `pending_count()` | Kutilayotgan chatlar soni. |
| `clear()` | Buferni tozalaydi. |

## `app/usecases/deliver_reply.py`

Tayyor javobni yetkazish.

| Sinf | Vazifasi |
|---|---|
| `DeliverReply` | Javobni bo'laklab, insondek pauzalar bilan yuboradi. |

## `app/usecases/generate_reply.py`

Javob matnini tayyorlash.

| Sinf | Vazifasi |
|---|---|
| `GenerateReply` | Suhbat tarixi + yangi xabar asosida ReplyPlan qaytaradi. |

**`GenerateReply` metodlari**

| Metod | Vazifasi |
|---|---|
| `build_messages()` | AI'ga yuboriladigan suhbat: tizim ko'rsatmasi + tarix + yangi xabar. |

## `app/usecases/should_reply.py`

Kelgan xabarga javob berish kerakmi — biznes qoidasi.

| Sinf | Vazifasi |
|---|---|
| `ReplyPolicy` | Javob berish shartlari (config'dan to'ldiriladi). |
| `ShouldReply` | Xabar javobga loyiqmi — ha/yo'q. |
