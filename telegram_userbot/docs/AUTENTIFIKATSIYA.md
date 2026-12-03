# Autentifikatsiya va vakolatlar

REST API ochiq emas: har bir so'rovda `X-API-Key` sarlavhasida kalit
yuboriladi. Kalit rolga bog'langan, rol esa amallarni cheklaydi.

## Rollar

| Rol | Daraja | Nimaga ruxsat |
|---|---|---|
| `viewer` | 1 | chatlar ro'yxati va tarixni o'qish |
| `operator` | 2 | yuqoridagilar + xabar yuborish |
| `admin` | 3 | hammasi, shu jumladan tarixni tozalash |

Daraja qancha katta bo'lsa, shuncha ko'p amal mumkin. Kichik rol katta
rolning amalini bajara olmaydi va `403` oladi.

## Yo'llar va talab qilinadigan rol

| Metod | Yo'l | Kerakli rol |
|---|---|---|
| `GET` | `/health` | — (ochiq) |
| `GET` | `/whoami` | `viewer` |
| `GET` | `/chats` | `viewer` |
| `GET` | `/chats/{chat_id}/messages` | `viewer` |
| `POST` | `/chats/{chat_id}/messages` | `operator` |
| `DELETE` | `/chats/{chat_id}` | `admin` |

`/health` yagona ochiq yo'l — uni monitoring tizimi kalitsiz chaqiradi.

## Kalitlarni sozlash

Kalitlar `.env` dagi `API_KEYS` o'zgaruvchisidan `kalit:rol` juftlari
sifatida o'qiladi:

```dotenv
API_KEYS=admin-3f9a:admin,operator-7c21:operator,viewer-b45e:viewer
```

Kalitlarni `secrets` moduli bilan yasash mumkin:

```bash
python -c "import secrets; print(secrets.token_hex(4))"
```

> **Muhim:** haqiqiy kalitlar `.env` faylida saqlanadi va git'ga
> qo'shilmaydi. `.env.example` da faqat namuna turadi.

Himoya faqat `API_KEYS` bo'sh bo'lmaganda yoqiladi. Kalitlar
sozlanmagan bo'lsa, API ochiq qoladi — bu lokal ishlab chiqish uchun
qulay, lekin ishlab chiqarishda `API_KEYS` albatta to'ldirilishi kerak.

## So'rov misoli

```bash
# Ruxsat berilgan: operator xabar yuboradi
curl -X POST http://127.0.0.1:8000/chats/11/messages \
     -H "X-API-Key: operator-7c21" \
     -H "Content-Type: application/json" \
     -d '{"text": "Salom, nima gap?"}'

# Rol yetmaydi: viewer xabar yubora olmaydi → 403
curl -X POST http://127.0.0.1:8000/chats/11/messages \
     -H "X-API-Key: viewer-b45e" -d '{"text": "Salom"}'

# Kalit yo'q → 401
curl http://127.0.0.1:8000/chats
```

## Javob kodlari

| Kod | Ma'nosi |
|---|---|
| `401` | kalit yuborilmagan yoki notanish |
| `403` | kalit to'g'ri, lekin rol yetmaydi |
| `2xx` | ruxsat berilgan |

`401` javobida `WWW-Authenticate: ApiKey` sarlavhasi ham qaytariladi.

## Kod qanday ishlaydi

`app/api/auth.py`:

- `Role` — rol va uning darajasi;
- `resolve_role(keys, api_key)` — kalitga mos rolni topadi;
- `require_role(required)` — FastAPI bog'liqligi: kalitni tekshirib,
  rolni qaytaradi yoki `401`/`403` beradi.

Kalit `secrets.compare_digest` bilan solishtiriladi — bu oddiy `==` ga
qaraganda vaqt bo'yicha xujumdan himoyalaydi.

## Namuna

`python scripts/demo_auth.py` — turli kalitlar bilan so'rovlarni yuborib,
natija jadvalini chiqaradi (server kerak emas):

```text
  Metod  Yo'l                      Kalit           Rol        Kod
  GET    /health                   —               ochiq      200
  GET    /chats                    —               kalitsiz   401
  GET    /chats                    viewer-b45e     viewer     200
  POST   /chats/11/messages        viewer-b45e     viewer     403
  POST   /chats/11/messages        operator-7c21   operator   201
  DELETE /chats/11                 operator-7c21   operator   403
  DELETE /chats/11                 admin-3f9a      admin      204
```

## Testlar

`tests/test_auth.py` — 12 test: rol darajalari, kalit topish, `401`,
`403`, ruxsat berilgan so'rovlar, `/whoami` va himoya o'chiq holati.
