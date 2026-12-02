# Arxitektura

Loyiha **oltiyoqlama (hexagonal)** arxitektura bo'yicha qurilgan: yadro
tashqi dunyoni bilmaydi, tashqi dunyo esa yadroga portlar orqali ulanadi.

## Qatlamlar

| Papka | Vazifasi | Bog'lanadi |
|---|---|---|
| `app/domain/` | obyektlar va qoidalar | stdlib |
| `app/ports/` | interfeyslar | `domain` |
| `app/usecases/` | ssenariylar | `domain`, `ports` |
| `app/adapters/` | portlarning bajarilishi | `ports` |
| `app/db/` | SQLite ulanishi va migratsiyalar | stdlib |
| `app/events/` | hodisalar shinasi va tayyor ishlovchilar | `ports`, `domain` |
| `app/api/` | REST interfeysi | `usecases` |
| `app/factories.py` | obyekt yasash (Factory) | `adapters` |
| `app/container.py` | composition root | hammasi |
| `app/handlers.py` | Telegram voqealari | `container` |

**Asosiy qoida:** strelka faqat pastga qarab turadi. `domain` hech kimni
import qilmaydi, `usecases` faqat `domain` va `ports` ni biladi. Shu sababli
yadroni Telegram ham, tarmoq ham, ma'lumotlar bazasi ham bo'lmagan muhitda
sinash mumkin.

## Portlar va ularning bajarilishi

| Port | Bajarilish | Qachon ishlatiladi |
|---|---|---|
| `AIProvider` | `OpenAIProvider` | haqiqiy model, bir nechta kalit bilan |
| `AIProvider` | `DemoAI` | testlar va tarmoqsiz demo |
| `MessageSender` | `TelethonSender` | Telegram'ga yuborish |
| `MessageSender` | `OutboxSender` | REST API va testlar |
| `MessageSender` | `ConsoleSender` | `demo/cli.py` |
| `HistoryStore` | `MemoryHistory` | tez, lekin qayta ishga tushganda yo'qoladi |
| `HistoryStore` | `JsonHistory` | `history.json` faylida saqlanadi |
| `HistoryStore` | `SqliteHistory` | `userbot.db`, tranzaksiya bilan |
| `EventBus` | `AsyncEventBus` | bitta jarayon ichida publish/subscribe |
| `StateStore` | `JsonStateStore` | `.ai on/off` holati `state.json` da |

Bitta portning bir nechta bajarilishi bo'lishi — almashtirishning kaliti.
Qaysi biri ishlatilishini `Settings` aytadi, kod o'zgarmaydi.

## Xabar qanday ishlanadi

```text
Telegram ──► handlers.py ──► ChatMessage
                                │
                     ShouldReply│  (yosh, kontakt, ehtimol, holat)
                                ▼
                          GenerateReply ──► AIProvider
                                │            (tarix + tizim ko'rsatmasi)
                                ▼
                            ReplyPlan
                                │
                      DeliverReply│  (limit, pauza, bo'laklar)
                                ▼
                        MessageSender ──► Telegram / Outbox / Konsol
```

REST API ham xuddi shu zanjirni chaqiradi: farqi faqat kirish nuqtasida
(`POST /chats/{id}/messages`) va chiqishda (`OutboxSender`).

## Uchta interfeys — bitta yadro

| Interfeys | Kirish | Chiqish |
|---|---|---|
| Telegram userbot | `handlers.py` | `TelethonSender` |
| Konsol demo | `demo/cli.py` | `ConsoleSender` |
| REST API | `app/api/routes.py` | `OutboxSender` |

Uchalasi ham `Container` orqali yig'iladi va bir xil use case'larni chaqiradi.

## Hodisalar

Use case'lar ishni bajarib, faktni hodisa sifatida e'lon qiladi; kim
tinglashi ular uchun muhim emas.

```text
handlers.py    ──► MessageReceived ─┐
GenerateReply  ──► ReplyGenerated  ├──► AsyncEventBus ──► LogListener
DeliverReply   ──► ReplyDelivered  ┘                   └► StatsListener
```

Bitta ishlovchi xato bersa, qolganlari hodisani baribir oladi. Batafsil:
[`HODISALAR.md`](HODISALAR.md).

## Konteynerlashtirish

Butun tizim bitta ikki bosqichli obrazga yig'iladi: `builder` venv ni
tayyorlaydi, `runtime` faqat kod va venv ni oladi. Obrazdan ikkita xizmat
ishlaydi — `api` (REST) va `bot` (Telegram). Yoziladigan fayllar `/data`
volume'ida qoladi, jarayon esa root emas (`USER bot`). Batafsil:
[`KONTEYNER.md`](KONTEYNER.md).

## Hujjatlar qanday yasaladi

Hujjat kod bilan birga yashaydi:

| Fayl | Manba |
|---|---|
| [`API.md`](API.md) | ilovaning OpenAPI sxemasi |
| [`openapi.json`](openapi.json) | ilovaning OpenAPI sxemasi |
| [`MODULLAR.md`](MODULLAR.md) | `app/` dagi docstring'lar |

Ular `python scripts/gen_docs.py` bilan qayta yasaladi, qo'lda tahrirlanmaydi.
`tests/test_docs.py` hujjat koddan orqada qolsa testni yiqitadi.
