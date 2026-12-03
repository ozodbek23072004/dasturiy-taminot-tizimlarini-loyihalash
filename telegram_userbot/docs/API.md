<!-- Bu fayl qo'lda yozilmagan: python scripts/gen_docs.py -->

# REST API — ma'lumotnoma

**Telegram AI Userbot — REST API** · versiya 1.0.0

Userbot yadrosi ustidagi HTTP interfeys. Xabarlar shu yerda qabul qilinadi, AI javobi tayyorlanadi va chat tarixi qaytariladi.

Mashina o'qiydigan shartnoma: [`openapi.json`](openapi.json).

## Yo'llar

| Metod | Yo'l | Tavsif | Muvaffaqiyatli javob |
|---|---|---|---|
| `GET` | `/health` | Xizmat holati | 200 |
| `GET` | `/metrics` | Prometheus ko'rsatkichlari | 200 |
| `GET` | `/whoami` | Joriy API kalitning roli | 200 |
| `GET` | `/chats` | Chatlar ro'yxati | 200 |
| `GET` | `/chats/{chat_id}/messages` | Chat tarixi | 200 |
| `POST` | `/chats/{chat_id}/messages` | Xabar yuborish va AI javobini olish | 201 |
| `DELETE` | `/chats/{chat_id}` | Chat tarixini tozalash | 204 |

## Batafsil

### `GET /health`

**Xizmat holati**

Bot ishlayaptimi, qaysi provayder va model bilan.

| Kod | Ma'nosi |
|---|---|
| 200 | Successful Response → `HealthOut` |

### `GET /metrics`

**Prometheus ko'rsatkichlari**

Ko'rsatkichlarni Prometheus matn formatida qaytaradi (scrape uchun).

| Kod | Ma'nosi |
|---|---|
| 200 | Successful Response |

### `GET /whoami`

**Joriy API kalitning roli**

Kalit qaysi rolga ega ekanini qaytaradi.

| Parametr | Joy | Turi | Majburiy |
|---|---|---|---|
| `x-api-key` | header | — | yo'q |

| Kod | Ma'nosi |
|---|---|
| 200 | Successful Response → `WhoAmI` |
| 401 | Kalit yaroqsiz |
| 422 | Validation Error → `HTTPValidationError` |

### `GET /chats`

**Chatlar ro'yxati**

Tarixi bor chatlar va ulardagi xabarlar soni.

| Parametr | Joy | Turi | Majburiy |
|---|---|---|---|
| `x-api-key` | header | — | yo'q |

| Kod | Ma'nosi |
|---|---|
| 200 | Successful Response |
| 401 | Kalit yaroqsiz |
| 422 | Validation Error → `HTTPValidationError` |

### `GET /chats/{chat_id}/messages`

**Chat tarixi**

Shu chat uchun saqlangan oxirgi xabarlar.

| Parametr | Joy | Turi | Majburiy |
|---|---|---|---|
| `chat_id` | path | integer | ha |
| `x-api-key` | header | — | yo'q |

| Kod | Ma'nosi |
|---|---|
| 200 | Successful Response → `ChatMessages` |
| 401 | Kalit yaroqsiz |
| 404 | Chat topilmadi |
| 422 | Validation Error → `HTTPValidationError` |

### `POST /chats/{chat_id}/messages`

**Xabar yuborish va AI javobini olish**

Xabarni qabul qiladi, AI javobini tayyorlaydi va bo'laklab yuboradi.

| Parametr | Joy | Turi | Majburiy |
|---|---|---|---|
| `chat_id` | path | integer | ha |
| `x-api-key` | header | — | yo'q |

**So'rov tanasi:** `MessageIn`

| Kod | Ma'nosi |
|---|---|
| 201 | Successful Response → `ReplyOut` |
| 400 | Xabar qoidasi buzildi |
| 401 | Kalit yaroqsiz |
| 403 | Ruxsat yo'q |
| 429 | Limit tugadi |
| 422 | Validation Error → `HTTPValidationError` |

### `DELETE /chats/{chat_id}`

**Chat tarixini tozalash**

Shu chatning suhbat tarixini o'chiradi.

| Parametr | Joy | Turi | Majburiy |
|---|---|---|---|
| `chat_id` | path | integer | ha |
| `x-api-key` | header | — | yo'q |

| Kod | Ma'nosi |
|---|---|
| 204 | Successful Response |
| 401 | Kalit yaroqsiz |
| 403 | Faqat admin uchun |
| 422 | Validation Error → `HTTPValidationError` |

## Modellar

### `ChatMessages`

Chat tarixi.

| Maydon | Turi | Majburiy | Tavsif |
|---|---|---|---|
| `chat_id` | integer | ha | — |
| `messages` | array | ha | — |

### `ChatSummary`

Chat haqida qisqa ma'lumot.

| Maydon | Turi | Majburiy | Tavsif |
|---|---|---|---|
| `chat_id` | integer | ha | — |
| `message_count` | integer | ha | — |

### `HealthOut`

Xizmat holati.

| Maydon | Turi | Majburiy | Tavsif |
|---|---|---|---|
| `status` | string | ha | — |
| `uptime_seconds` | number | ha | — |
| `ai_enabled` | boolean | ha | — |
| `ai_provider` | string | ha | — |
| `model` | string | ha | — |
| `history_backend` | string | ha | — |
| `split_strategy` | string | ha | — |
| `replies_sent` | integer | ha | — |

### `MessageIn`

Yangi xabar (savol) yuborish uchun so'rov.

| Maydon | Turi | Majburiy | Tavsif |
|---|---|---|---|
| `text` | string | ha | Xabar matni |
| `sender_id` | integer | yo'q | Yuboruvchi ID (berilmasa chat_id olinadi) |
| `message_id` | integer | yo'q | Xabar raqami |

### `MessageOut`

Tarixdagi bitta xabar.

| Maydon | Turi | Majburiy | Tavsif |
|---|---|---|---|
| `role` | string | ha | — |
| `content` | string | ha | — |

### `ReplyOut`

AI javobi va uning bo'laklari.

| Maydon | Turi | Majburiy | Tavsif |
|---|---|---|---|
| `chat_id` | integer | ha | — |
| `parts` | array | ha | Xabar bo'lib yuborilgan qismlar |
| `raw` | string | ha | AI qaytargan to'liq matn |
| `sent` | boolean | ha | Javob yuborildimi (limit tugamagan bo'lsa) |
| `typing_seconds` | array | ha | Har bo'lak uchun yozish vaqti |

### `WhoAmI`

Joriy API kalitning roli va himoya holati.

| Maydon | Turi | Majburiy | Tavsif |
|---|---|---|---|
| `role` | string | ha | Rol: viewer, operator yoki admin |
| `auth_enabled` | boolean | ha | API kalitlari sozlanganmi |
