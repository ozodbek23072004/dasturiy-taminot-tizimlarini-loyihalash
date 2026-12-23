<!-- Bu fayl qo'lda yozilmagan: python scripts/gen_docs.py -->

# Modullar va interfeyslar

Har bir modulning vazifasi va ommaviy interfeyslari. Tavsiflar to'g'ridan-to'g'ri koddagi docstring'lardan olinadi, shuning uchun hujjat bilan kod bir xil manbadan chiqadi.

## `app/__init__.py`

Telegram AI Userbot — dasturiy modullar to'plami.

## `app/account_actions.py`

Telegram akkaunti uchun bir martalik amallar.

| Sinf | Vazifasi |
|---|---|
| `Confirmation` | Egasi tasdiqlagandan keyingina bajariladigan amal. |
| `UsageError` | Akkaunt egasiga ko‘rsatish mumkin bo‘lgan xato. |
| `AccountActions` | Telegram amallarini bitta akkaunt doirasida bajaradi. |

**`AccountActions` metodlari**

| Metod | Vazifasi |
|---|---|
| `target()` | Manzilni Telegram obyektiga aylantiradi. |
| `listing()` | Suhbatlar yoki kontaktlarning bitta sahifasini chiqaradi. |
| `directory()` | Telegram obyektlarini turi bilan sahifalab beradi. |
| `send()` | Bitta manzilga oddiy matn yuboradi. |
| `delete()` | O‘chirishdan avval xabarning chatga tegishliligini tekshiradi. |
| `create()` | Yopiq kanal yoki superguruh yaratadi. |
| `profile()` | Ism va ixtiyoriy familiyani yangilaydi. |
| `rename()` | Telegram profilidagi nom maydonlarini saqlaydi. |
| `photo()` | Telegram rasmini profilga yuklaydi. |
| `upload_photo()` | Tayyor JPEG faylni akkauntga o‘rnatadi. |
| `contact()` | Kontaktni saqlaydi yoki olib tashlashni tasdiqqa qo‘yadi. |

| Funksiya | Vazifasi |
|---|---|
| `def split_pair(text, usage)` | Manzil va qolgan matnni ajratadi. |
| `def positive_int(text)` | Sahifa yoki xabar raqamini tekshiradi. |
| `def label(entity)` | Telegram ID va qisqa nomni qaytaradi. |

## `app/account_commands.py`

Har bir sessiya uchun faqat Saqlangan xabarlarda ishlaydigan buyruqlar.

| Sinf | Vazifasi |
|---|---|
| `AccountCommands` | Akkaunt egasining buyruqlarini ketma-ket ishlaydi. |

**`AccountCommands` metodlari**

| Metod | Vazifasi |
|---|---|
| `receive()` | Faqat egasining o‘ziga yozgan xabarini qabul qiladi. |
| `run()` | Buyruqni bajarib, egasiga natija yoki xato qaytaradi. |
| `dispatch()` | Buyruq uchun amalni tanlaydi va bir martalik tasdiqni tekshiradi. |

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
| `describe()` | Rasm yoki WAV dan matn oladi. Faylga alohida suhbat konteksti berilmaydi. |
| `models()` | Provayder hisobida ko‘rinadigan modellarni oladi. |
| `close()` | Umumiy HTTP ulanishlarini yopadi. |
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

| Funksiya | Vazifasi |
|---|---|
| `def create_app(settings)` | Eski REST API faqat bevosita chaqirilganda yuklanadi. |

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

## `app/panel/__init__.py`

Bitta administrator boshqaradigan Telegram loyihalari.

## `app/panel/account.py`

Panel uchun Telegram ma’lumotlari va har bir ulanishga alohida tasdiqlar.

| Sinf | Vazifasi |
|---|---|
| `_Pending` | — |
| `PanelAccount` | Loyiha Telegram sessiyasiga tegishli panel amallari. |

**`PanelAccount` metodlari**

| Metod | Vazifasi |
|---|---|
| `available()` | Panelda boshqarish mumkin bo‘lgan manzillarni tekshiradi. |
| `directory()` | Chatlar yoki kontaktlar nomini va aniq Telegram ID sini qaytaradi. |
| `messages()` | Tanlangan manzilni tekshiradi va bir sahifa matnni oladi. |
| `prepare()` | O‘chirishni joriy admin va akkauntga bog‘laydi. |
| `confirm()` | Bir martalik tasdiqni tekshiradi va amalni bajaradi yoki bekor qiladi. |

| Funksiya | Vazifasi |
|---|---|
| `def profile_jpeg(encoded)` | Rasmni tekshiradi va metama’lumotlarsiz kvadrat JPEG tayyorlaydi. |

## `app/panel/account_routes.py`

Admin panelining loyiha bo‘yicha ajratilgan Telegram so‘rovlari.

| Sinf | Vazifasi |
|---|---|
| `_Input` | — |
| `_List` | — |
| `_History` | — |
| `_Send` | — |
| `_Permission` | — |
| `_Schedule` | — |
| `_Post` | — |
| `_Delete` | — |
| `_Create` | — |
| `_Profile` | — |
| `_Rename` | — |
| `_Photo` | — |
| `_Add` | — |
| `_Remove` | — |
| `_Confirm` | — |

| Funksiya | Vazifasi |
|---|---|

## `app/panel/archive.py`

Shaxsiy yozishmalar va qayta aloqa navbati.

| Sinf | Vazifasi |
|---|---|
| `Contact` | Telegram suhbatidagi shaxsning aloqa ma’lumotlari. |
| `Archive` | Har loyiha uchun xabar va vazifalarni SQLite ichida saqlaydi. |
| `Context` | Arxiv saqlanadi, AI ga faqat shu suhbatning cheklangan qismi beriladi. |

**`Contact` metodlari**

| Metod | Vazifasi |
|---|---|
| `from_user()` | Telegram profilidan arxiv yozuvini tayyorlaydi. |

**`Archive` metodlari**

| Metod | Vazifasi |
|---|---|
| `add()` | Xabarni bir marta saqlab, suhbat ko‘rsatkichini yangilaydi. |
| `chats()` | Ism, username va ID bo‘yicha so‘nggi suhbatlarni topadi. |
| `thread()` | Tanlangan suhbatdagi xabarlar va faol rejani ko‘rsatadi. |
| `cancel()` | Yuborish boshlanmagan rejani yoki noaniq yetkazish belgisini olib tashlaydi. |
| `schedule()` | Ochiq suhbatning yagona qayta aloqa vaqtini belgilaydi. |
| `due()` | Muddati yetgan vazifalarni vaqt bo‘yicha oladi. |
| `claim()` | Vazifani faqat bitta yuboruvchi egallashiga imkon beradi. |
| `finish()` | Natijaga ko‘ra vazifani tugatadi yoki qayta urinish vaqtini saqlaydi. |
| `target()` | Sessiya yangilanganda ham Telegram ID bo‘yicha murojaat qilish uchun manzilni tiklaydi. |

**`Context` metodlari**

| Metod | Vazifasi |
|---|---|
| `get()` | Joriy xabarlargacha bo‘lgan chegaralangan kontekstni oladi. |

## `app/panel/autopost.py`

Kanal bo‘yicha kunlik avtopost navbati va bir martalik nashr.

| Sinf | Vazifasi |
|---|---|
| `Plans` | SQLite bilan birga saqlanadigan kanal jadvallari. |

**`Plans` metodlari**

| Metod | Vazifasi |
|---|---|
| `get()` | Panel uchun mavzu, mahalliy vaqt va so‘nggi natijani qaytaradi. |
| `save()` | Vaqtlar bo‘yicha bugungi urinishlarni saqlab, jadvalni birga yangilaydi. |
| `used()` | Oldin e’lon qilingan yoki yuborish boshlangan manbalarni qaytaradi. |
| `run()` | Har bir mahalliy vaqtni kuniga bir marta band qiladi. |

## `app/panel/conversation.py`

Panel sinovi va Telegram uchun bir xil suhbat konteksti.

| Funksiya | Vazifasi |
|---|---|
| `def build_messages(project, instructions, now, facts, history, text)` | Faktlar va yozishmalarni tizim ko‘rsatmalaridan alohida saqlaydi. |

## `app/panel/delivery.py`

Telegramga yetkazish, direktor buyrug‘i va navbatni bajarish.

| Sinf | Vazifasi |
|---|---|
| `Delivery` | Loyiha nomidan yuborilgan xabarlar va vazifalarni boshqaradi. |

**`Delivery` metodlari**

| Metod | Vazifasi |
|---|---|
| `send()` | Telegram tasdiqlagan xabarni arxivga qo‘shadi. |
| `blocked()` | Xizmat va boshqariladigan akkauntlarga avtomatik murojaatni cheklaydi. |
| `command()` | Direktor topshirig‘ini tekshirib, natijani o‘ziga bildiradi. |
| `deliver_due()` | Har bir tayyor vazifani o‘z suhbatida bir marta bajaradi. |

## `app/panel/directives.py`

Direktor faqat o‘zi ko‘rsatgan yagona shaxsga matn jo‘nata oladi.

| Funksiya | Vazifasi |
|---|---|
| `def address(text)` | Faqat aniq buyruqdagi yagona Telegram manzilini oladi. |
| `async def compose(provider, model, timeout, text)` | Tayyor iqtibosni saqlaydi yoki bilvosita gapni xabarga aylantiradi. |

## `app/panel/documents.py`

Ishonchsiz Telegram hujjatlari uchun cheklangan alohida jarayon.

| Funksiya | Vazifasi |
|---|---|
| `def office(raw, ext)` | Word paragraflari yoki Excel kataklarini matnga o‘giradi. |
| `def lines(raw, ext)` | Fayl turiga mos ravishda matnni qismlab o‘qiydi. |
| `def extract(raw, ext)` | Bo‘sh satrlarni tashlab, matn hajmini chegaralaydi. |

## `app/panel/excel.py`

Loyihaning Excel nusxasini Telegram hodisalarini ushlab turmasdan yangilaydi.

| Sinf | Vazifasi |
|---|---|
| `Exports` | Excel nusxalarini navbat bilan yaratadi. |

**`Exports` metodlari**

| Metod | Vazifasi |
|---|---|
| `path()` | Nusxa manzilini loyiha identifikatoridan yasaydi. |
| `refresh()` | Tayyor faylni eski nusxa o‘rniga atomar ko‘chiradi. |
| `flush()` | O‘zgargan loyihalarni mustaqil ravishda eksport qiladi. |
| `maintain()` | Yaqin vaqtdagi o‘zgarishlarni guruhlab, diskka yozadi. |

| Funksiya | Vazifasi |
|---|---|

## `app/panel/knowledge.py`

Mijozga ko‘rsatish mumkin bo‘lgan fayllarni qidiriladigan matnga o‘giradi.

| Funksiya | Vazifasi |
|---|---|
| `def parse(file)` | Faylni to‘liq tekshiradi. Xatoda mavjud bazaga tegilmaydi. |

## `app/panel/lead_routes.py`

Faqat admin uchun lidlar, Excel va hisobot qabul qiluvchisi.

| Sinf | Vazifasi |
|---|---|
| `Recipient` | Telegram manzili va ikkinchi so‘rovda tasdiqlangan ID. |

| Funksiya | Vazifasi |
|---|---|
| `async def leads(request, key, status, offset)` | Bitta loyihaning filtrlangan lidlar sahifasini qaytaradi. |
| `async def mark(request, key, status, uid)` | Tanlangan lid holatini o‘zgartiradi. |
| `async def spreadsheet(request, key)` | Eng yangi Excel nusxasini yuklashga beradi. |
| `async def configure(request, key, data)` | Avval Telegram akkauntini ko‘rsatadi, ID tasdiqlangach hisobotni yoqadi. |
| `async def disable(request, key)` | Pauzadagi loyiha uchun ham hisobotni o‘chiradi. |
| `async def chats(request, key, q, offset, planned)` | Ism, username va ID bo‘yicha so‘nggi suhbatlarni topadi. |
| `async def thread(request, key, uid, before)` | Tanlangan suhbatdagi xabarlar va faol rejani ko‘rsatadi. |
| `async def cancel_followup(request, key, uid)` | Admin tanlagan suhbatning qayta aloqa rejasini bekor qiladi. |

## `app/panel/leads.py`

Lidni mahalliy qoidalar bilan aniqlash va loyihalar bo‘yicha saqlash.

| Sinf | Vazifasi |
|---|---|
| `Status` | Administrator belgilaydigan savdo bosqichi. |
| `Interest` | Aniqlangan qiziqish sababi, darajasi va ixtiyoriy raqam. |
| `LeadBook` | Har loyiha va Telegram ID uchun bitta lid yuritadi. |

**`LeadBook` metodlari**

| Metod | Vazifasi |
|---|---|
| `record()` | Kiruvchi xabarni sanaydi va qiziqish aniqlansa lidni yangilaydi. |
| `change()` | Lidning savdo bosqichini saqlaydi. |
| `counts()` | Har bir bosqichdagi lidlar sonini oladi. |
| `page()` | Lidlarni oxirgi murojaat vaqti bo‘yicha qaytaradi. |

| Funksiya | Vazifasi |
|---|---|
| `def classify(text)` | Mijoz matnidan qiziqish belgisini qidiradi. |

## `app/panel/media.py`

Telegram fayllari diskka yozilmaydi. Faqat matn va nom arxivga tushadi.

| Sinf | Vazifasi |
|---|---|
| `Content` | Arxiv matni va mijozning bevosita so‘rovini ajratadi. |
| `Reader` | Telegram hujjati, rasmi va ovozini suhbat matniga aylantiradi. |

**`Reader` metodlari**

| Metod | Vazifasi |
|---|---|
| `read()` | Hajmni tekshiradi va fayl ochilmasa mijozga tushunarli sabab beradi. |

| Funksiya | Vazifasi |
|---|---|
| `async def process(raw)` | Faylni vaqt chegarasi bilan alohida jarayonda qayta ishlaydi. |
| `async def audio_wav(raw, codec)` | Ovozli xabarni bitta kanalli WAV ga o‘giradi. |

## `app/panel/models.py`

Panelning so‘rov va saqlash modellari.

| Sinf | Vazifasi |
|---|---|
| `Policy` | Barcha loyihalar uchun ko‘rsatma va standart model. |
| `Profile` | Loyihaning vazifasi, nomi va ixtiyoriy model tanlovi. |
| `Project` | Panelga qaytariladigan loyiha, sessiya sirlarisiz. |
| `Phone` | Xalqaro formatdagi Telegram raqami. |
| `Secret` | Faqat shu so‘rovda ishlatiladigan kod yoki parol. |
| `Upload` | JSON orqali hajmi cheklangan fayl. |
| `Save` | Fayl berilmasa eski bazani saqlash yoki olib tashlash mumkin. |
| `Question` | Telegramga yuborilmaydigan sinov savoli. |

## `app/panel/news.py`

Kalitsiz RSS qidiruvi va yangiliklarning chop etilgan vaqtini tekshirish.

| Sinf | Vazifasi |
|---|---|
| `Source` | Qidiruv natijasi va ma’lum bo‘lsa uning nashr vaqti. |

| Funksiya | Vazifasi |
|---|---|
| `def published(value, now)` | Sanasi noma’lum, eskirgan yoki kelajakdagi maqolalarni chetlatadi. |
| `async def latest(client, query, now)` | Bir nechta nashrdan mavzuga tegishli maqolalarni yangisidan boshlab oladi. |

## `app/panel/planning.py`

Mijozning qayta aloqa haqidagi kelishuvini mahalliy vaqtga bog‘lash.

| Funksiya | Vazifasi |
|---|---|
| `def declines(text)` | Mijoz qayta aloqani rad etganini tekshiradi. |
| `def local_date(text, now)` | Aniq hafta kuni yoki nisbiy muddatni AI xizmatidan mustaqil hisoblaydi. |
| `def parse_answer(answer, now)` | Reja belgisini mijozga ko‘rinadigan javobdan ajratib, muddatni tekshiradi. |
| `def reminder(text)` | Kelishilgan suhbatni davom ettirish uchun qisqa matn tanlaydi. |

## `app/panel/post_photo.py`

Tanlangan maqolaning muqova rasmini tekshirish va Telegramga tayyorlash.

| Sinf | Vazifasi |
|---|---|
| `_Metadata` | — |

**`_Metadata` metodlari**

| Metod | Vazifasi |
|---|---|
| `handle_starttag()` | Maqola muallifi ko‘rsatgan muqova manzillarini ajratadi. |

| Funksiya | Vazifasi |
|---|---|
| `async def find(source, caption)` | Manba rasmini oladi, mos kelmasa matnli postga qaytadi. |

## `app/panel/publishing.py`

Ommaviy xabarlar uchun shaxsiy suhbat tarixidan ajratilgan ko‘rsatmalar.

| Funksiya | Vazifasi |
|---|---|
| `def public_messages(store, project, text, now)` | Guruh javobi yoki kanal posti uchun alohida kontekst tuzadi. |

## `app/panel/reports.py`

Mahalliy vaqt bilan hisoblangan davrlar va Telegram hisobotlari.

| Sinf | Vazifasi |
|---|---|
| `Period` | Ikki mahalliy kechki chegara orasidagi davr. |
| `Reports` | Loyiha bo‘yicha hisobot sozlamalari va jo‘natilgan davrlarni saqlaydi. |

**`Reports` metodlari**

| Metod | Vazifasi |
|---|---|
| `director()` | Panelga faqat tasdiqlangan ism va ID ni qaytaradi. |
| `configure()` | Qabul qiluvchini saqlaydi yoki hisobotlarni o‘chiradi. |
| `summary()` | Mijoz ma’lumotlarini kiritmasdan davr ko‘rsatkichlarini jamlaydi. |
| `deliver()` | Muddati kelgan davrlarni birga yuboradi va muvaffaqiyatli yetkazishni qayd etadi. |

| Funksiya | Vazifasi |
|---|---|
| `def report_day(now)` | Har bir hodisani u kiradigan hisobot sanasiga bog‘laydi. |
| `def latest_periods(now)` | Oxirgi yakunlangan kun, hafta va oyni topadi. |
| `async def find_director(client, address)` | Shaxsiy akkauntni tekshiradi. Raqamli ID ni faqat dialoglardan qidiradi. |
| `def director_label(user)` | Tasdiqlash uchun Telegramdagi ism va foydalanuvchi nomini ko‘rsatadi. |

## `app/panel/research.py`

Kanal mavzusini qidirish va topilgan manbaga bog‘langan post tayyorlash.

| Funksiya | Vazifasi |
|---|---|
| `async def search(query, mode, key, used)` | Faqat belgilangan qidiruv xizmatlariga murojaat qiladi. |
| `async def prepare(worker, topic, mode, used, now)` | AI qidiruv iborasini yaratadi va avval ishlatilmagan manbalardan birini tanlaydi. |

## `app/panel/server.py`

Yagona admin uchun mustaqil FastAPI serveri.

| Sinf | Vazifasi |
|---|---|
| `Access` | Faqat bitta admin sessiyasi va kirish urinishlari cheklovi. |

**`Access` metodlari**

| Metod | Vazifasi |
|---|---|
| `login()` | Yangi kirishda eski admin sessiyasini bekor qiladi. |
| `require()` | Tasdiqlangan brauzer sessiyasini talab qiladi. |

| Funksiya | Vazifasi |
|---|---|
| `def create_panel(settings, folder)` | Boshqa jarayon bilan bir sessiyani ishlatmaydigan server yasaydi. |

## `app/panel/store.py`

Loyiha sozlamalari, shifrlangan Telegram sessiyalari va FTS5 qidiruvi.

| Sinf | Vazifasi |
|---|---|
| `Store` | Bitta panel uchun SQLite ombori. Barcha yozuvlar event loop ichida. |

**`Store` metodlari**

| Metod | Vazifasi |
|---|---|
| `ai_enabled()` | Shaxsiy chatlar uchun standart ruxsatni va manzil istisnolarini o‘qiydi. |
| `set_ai()` | Ruxsatni saqlaydi va o‘chirilgan chatdagi kutilayotgan eslatmalarni bekor qiladi. |
| `policy()` | Umumiy ko‘rsatmani o‘qiydi. |
| `configure()` | Barcha loyihalar uchun ko‘rsatmani yangilaydi. |
| `projects()` | Oxirgi qo‘shilgan loyiha birinchi chiqadi. |
| `get()` | Mavjud bo‘lmagan loyiha uchun KeyError beradi. |
| `session()` | Faqat Telegram ulanishi uchun sessiyani ochadi. |
| `save()` | Sozlamalar va bilim bazasini bitta tranzaksiyada saqlaydi. |
| `answered()` | Muvaffaqiyatli yetkazilgan javobni sanaydi. |
| `delete()` | Loyihani bazasi bilan birga olib tashlaydi. |
| `context()` | Kichik bazani to‘liq, katta bazadan mos satrlarni BM25 tartibida oladi. |

| Funksiya | Vazifasi |
|---|---|
| `def private_file(path, initial)` | Birinchi ishga tushirishda faqat egasi o‘qiy oladigan fayl yaratadi. |

## `app/panel/telegram.py`

Telegram ulanish jarayoni va qayta ishga tushganda sessiyalarni tiklash.

| Sinf | Vazifasi |
|---|---|
| `Pending` | Vaqtinchalik login. Kod va parol saqlanmaydi. |
| `Manager` | Boshqaruv amallari ketma-ket, turli loyihalardagi suhbatlar parallel. |

**`Manager` metodlari**

| Metod | Vazifasi |
|---|---|
| `ready()` | Haqiqiy provayder va Telegram sozlamalarini tekshiradi. |
| `snapshot()` | Boshqaruv uchun dolzarb holatni qaytaradi. |
| `begin()` | Yangi yoki qayta ulanadigan akkauntga kod so‘raydi. |
| `verify()` | Telegram kodi, kerak bo‘lsa ikki bosqichli parol bilan tasdiqlaydi. |
| `create()` | Tasdiqlangan sessiyani loyiha bilan birga saqlaydi va ishga tushiradi. |
| `cancel()` | Yakunlanmagan ulanishni yopadi. |
| `switch()` | Pauzani saqlaydi, ishga tushirganda eski sessiyani tekshiradi. |
| `delete()` | Sessiyani Telegramda bekor qilishga urinadi va mahalliy loyihani o‘chiradi. |
| `post_loop()` | Faol kanallarning kunlik avtopost vaqtlarini tekshiradi. |
| `followup_loop()` | Faol loyihalar uchun muddati kelgan qayta aloqalarni ishga tushiradi. |
| `report_loop()` | Faol loyihalarning hisobot muddatlarini tekshiradi. |
| `maintain()` | Uzilgan sessiyalarni tiklaydi va eskirgan loginlarni tozalaydi. |
| `close()` | To‘liq to‘xtashda saqlangan sessiyalarni saqlab qoladi. |

| Funksiya | Vazifasi |
|---|---|

## `app/panel/worker.py`

Loyiha ichidagi shaxsiy suhbatlar va sinov uchun yagona AI yo‘li.

| Sinf | Vazifasi |
|---|---|
| `Engine` | Barcha loyihalar HTTP mijozlarini bo‘lishadi, suhbatlarni esa ajratadi. |
| `Worker` | Bitta Telegram akkaunti uchun mustaqil navbat, xotira va limit. |

**`Engine` metodlari**

| Metod | Vazifasi |
|---|---|
| `reply()` | Yangilangan sozlamalar va faqat shu loyiha bilimlari asosida javob beradi. |

**`Worker` metodlari**

| Metod | Vazifasi |
|---|---|
| `lock()` | Bitta mijoz xabarlarini ketma-ket ishlash uchun qulf qaytaradi. |
| `model()` | Loyiha yoki umumiy modelni tanlaydi. |
| `is_director()` | Xabar muallifini tasdiqlangan direktor ID si bilan solishtiradi. |
| `allow()` | Loyiha javob limitidan bitta urinish oladi. |
| `enabled()` | Ishlayotgan loyiha va manzil ruxsatini tekshiradi. |
| `public_text()` | Shaxsiy tarixsiz ommaviy matn tayyorlaydi. |
| `receive()` | Shaxsiy xabarni qabul qilib, bitta suhbatdagi tezkor xabarlarni jamlaydi. |
| `reset_context()` | Sozlama o‘zgarganda avvalgi ko‘rsatma bilan yaratilgan javobni bekor qiladi. |
| `stop()` | Yangi javoblarni to‘xtatadi va Telegram ulanishini yopadi. |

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

**`ShouldReply` metodlari**

| Metod | Vazifasi |
|---|---|
| `eligible()` | Tasodifiy javob ehtimolidan oldin xabarni qabul qilish qoidalarini tekshiradi. |
| `sample()` | Javob berish ehtimolini qo‘llaydi. |
