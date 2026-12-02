# Hodisalar

Yadro "nima bo'ldi" degan faktlarni **hodisa** sifatida e'lon qiladi, ularni
esa **ishlovchilar** tinglaydi. Bu publish/subscribe: e'lon qiluvchi kim
tinglayotganini bilmaydi.

Masalan, `DeliverReply` jurnal, statistika yoki tashqi veb-hook haqida hech
narsa bilmaydi — u faqat `ReplyDelivered` hodisasini e'lon qiladi. Yangi
ishlovchi qo'shish uchun use case kodi o'zgarmaydi.

## Hodisa turlari

| Hodisa | Qachon e'lon qilinadi | Maydonlar |
|---|---|---|
| `MessageReceived` | xabar javobga loyiq topilganda | `chat_id`, `sender_id`, `text_length` |
| `ReplyGenerated` | AI javobi bo'laklarga ajratilganda | `chat_id`, `parts`, `chars` |
| `ReplyDelivered` | javob yuborilib, tarixga yozilganda | `chat_id`, `parts`, `chars` |
| `ReplySkipped` | javob yuborilmaganda | `chat_id`, `reason` |
| `HistoryCleared` | suhbat xotirasi tozalanganda | `chat_id` |

Hodisalar `frozen` dataclass: ular o'tmishni bildiradi, shuning uchun
o'zgartirilmaydi. Har birida `occurred_at` va `name` bor.

## Shina

`app/events/bus.py` dagi `AsyncEventBus` — `EventBus` portining bajarilishi:

```python
bus = AsyncEventBus()
bus.subscribe(ReplyDelivered, on_delivered)     # aniq turga
bus.subscribe(Event, stats)                     # barcha hodisalarga

await bus.publish(ReplyDelivered(chat_id=7, parts=2, chars=84))
```

Xususiyatlari:

- **Tartib** — ishlovchilar ro'yxatga olingan tartibda chaqiriladi.
- **Izolyatsiya** — bitta ishlovchi xato bersa, qolganlari hodisani baribir
  oladi; xato jurnalga yoziladi va `bus.errors` hisoblagichi oshadi.
- **Sinxron + asinxron** — ishlovchi oddiy funksiya ham, `async def` ham
  bo'lishi mumkin.
- `publish()` nechta ishlovchi muvaffaqiyatli ishlaganini qaytaradi.

## Tayyor ishlovchilar

| Ishlovchi | Vazifasi |
|---|---|
| `LogListener` | har bir hodisani jurnalga yozadi, nomlarini eslab qoladi |
| `StatsListener` | hodisa turi bo'yicha hisoblagich, `snapshot()` beradi |
| `CollectListener` | hodisalarni ro'yxatga yig'adi — test va demo uchun |

`Container` shinani yasaydi va `LogListener` bilan `StatsListener` ni
barcha hodisalarga obuna qiladi.

## Qayerda e'lon qilinadi

| Joy | Hodisa |
|---|---|
| `app/handlers.py` (Telegram) | `MessageReceived`, `HistoryCleared` |
| `app/usecases/generate_reply.py` | `ReplyGenerated`, `ReplySkipped` |
| `app/usecases/deliver_reply.py` | `ReplyDelivered`, `ReplySkipped` |

REST API ham xuddi shu use case'larni chaqiradi, shuning uchun u yerdan
kelgan xabarlar ham hodisa tug'diradi.

## Tekshirish

```bash
python scripts/demo_events.py       # obuna, tartib, izolyatsiya
pytest -v tests/test_events.py      # 14 test
```
