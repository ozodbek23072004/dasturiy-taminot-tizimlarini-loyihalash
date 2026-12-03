# Jurnal, ko'rsatkichlar va monitoring

Tizim uch narsani beradi: **jurnal** (nima bo'ldi), **ko'rsatkichlar**
(nechta va qancha) va **monitoring nuqtasi** (`/metrics`). Uchtasi ham
`app/monitoring/` paketida.

## Ko'rsatkichlar registri

`app/monitoring/metrics.py` dagi `Metrics` — uch turdagi o'lchov:

| Tur | Ma'nosi | Misol |
|---|---|---|
| `counter` | faqat oshadi | `userbot_http_requests_total` |
| `gauge` | hozirgi qiymat | `userbot_uptime_seconds` |
| `summary` | kuzatuvlar to'plami | `userbot_http_request_duration_seconds` |

```python
metrics.inc("userbot_http_requests_total", {"method": "GET", "status": "200"})
metrics.gauge("userbot_uptime_seconds", 12.5)
metrics.observe("userbot_http_request_duration_seconds", 0.003, {"method": "GET"})
```

Registr `threading.Lock` bilan himoyalangan: FastAPI so'rovlarni
threadpool'da bajaradi, shuning uchun bir vaqtda yozish xavfsiz.

## Prometheus formati

`metrics.render()` — Prometheus o'qiy oladigan matn:

```text
# HELP userbot_http_requests_total Jami HTTP so'rovlar
# TYPE userbot_http_requests_total counter
userbot_http_requests_total{method="GET",status="200"} 3
userbot_http_requests_total{method="GET",status="404"} 1

# HELP userbot_http_request_duration_seconds HTTP so'rov davomiyligi (sekund)
# TYPE userbot_http_request_duration_seconds summary
userbot_http_request_duration_seconds{method="GET",quantile="0.5"} 0.0021
userbot_http_request_duration_seconds_count{method="GET"} 4
userbot_http_request_duration_seconds_sum{method="GET"} 0.018
```

Summary uchun `quantile` (0.5, 0.95, 0.99), `_count` va `_sum` chiqadi.

## So'rov jurnali

`app/monitoring/middleware.py` dagi `RequestLogMiddleware` har bir
so'rovni o'lchaydi:

- davomiylikni `userbot_http_request_duration_seconds` ga yozadi;
- `userbot_http_requests_total{method,status}` ni oshiradi;
- natijani jurnalga chiqaradi: `GET /chats → 200 (3 ms)`.

Xato bo'lsa — 500 qayd etiladi va to'liq stack jurnalga tushadi.

## Hodisa ko'rsatkichlari

`MetricsListener` hodisalar shinasiga obuna bo'ladi va har bir hodisani
`userbot_events_total{event="..."}` hisoblagichiga aylantiradi:

```text
userbot_events_total{event="ReplyDelivered"} 1
userbot_events_total{event="ReplyGenerated"} 1
```

Shu tufayli biznes hodisalari (javob tayyorlandi, yuborildi, o'tkazib
yuborildi) ham monitoringda ko'rinadi.

## `/metrics` nuqtasi

`GET /metrics` — Prometheus scrape qiladigan yagona nuqta. U qo'shimcha
gauge'larni ham yangilaydi: uptime, AI holati va yuborilgan javoblar soni.

```bash
curl http://127.0.0.1:8000/metrics
```

`/health` kabi `/metrics` ham kalitsiz ochiq — monitoring tizimi API
kalitini yubormaydi. Ishlab chiqarishda uni tarmoq darajasida cheklash
tavsiya etiladi.

## JSON jurnal

Standart jurnal odam o'qiydigan matn. Log yig'uvchi tizim uchun har bir
yozuvni bitta JSON qatorga aylantirish mumkin:

```bash
LOG_FORMAT=json python -m app.api
```

```json
{"time": "2026-12-03T11:20:00", "level": "INFO", "logger": "userbot", "message": "GET /chats → 200 (3 ms)"}
```

Format `app/monitoring/logging.py` dagi `JsonFormatter` da.

## Namuna

`python scripts/demo_metrics.py` — server kerak emas. So'rovlar yuboradi,
jurnal yozuvlarini va `/metrics` javobini chiqaradi:

```text
================================================================
  Monitoring demosi — so'rovlar
================================================================
  GET   /health                    → 200
  GET   /chats                     → 200
  POST  /chats/11/messages         → 201
  GET   /chats                     → 200
  GET   /nope                      → 404

================================================================
  Jurnal (INFO)
================================================================
    INFO    | GET /health → 200 (12 ms)
    INFO    | Hodisa: ReplyGenerated
    INFO    | Hodisa: ReplyDelivered
    INFO    | POST /chats/11/messages → 201 (4 ms)
    INFO    | GET /nope → 404 (1 ms)
```

## Testlar

`tests/test_metrics.py` — 10 test: counter, gauge, summary, yorliqlar,
`/metrics` javobi, 404 hisobi, hodisa hisoblagichi va JSON format.