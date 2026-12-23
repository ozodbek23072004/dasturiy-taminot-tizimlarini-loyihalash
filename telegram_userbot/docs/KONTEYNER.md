# Konteynerlashtirish

Asosiy `api` xizmati admin panelini va barcha Telegram loyihalarini ishga tushiradi.
`bot` profili eski bir akkauntli rejim uchun. Ayni akkauntni ikkala xizmatda ishlatmang.

## Obraz nega ikki bosqichli

`Dockerfile` da ikkita `FROM` bor:

| Bosqich | Nima qiladi | Natija |
|---|---|---|
| `builder` | venv yasaydi va `requirements.txt` ni o'rnatadi | `/opt/venv` |
| `runtime` | faqat tayyor venv va kodni ko'chiradi | yengil obraz |

Kutubxonalar bir marta yig'iladi, keyin ikkinchi bosqichga nusxalanadi.
Shu sababli pip, kesh va kompilyatorlar oxirgi obrazga tushmaydi.

## Xavfsizlik

- `USER bot` — jarayon root emas, buzilish yuz bersa huquqlar cheklangan.
- `.dockerignore` ichida `.env`, `*.session`, `userbot.db` — sirlar va
  sessiya fayli build kontekstiga umuman kirmaydi.
- `tests/` va `docs/` ham obrazga ko'chirilmaydi.

## Ma'lumotlar qayerda qoladi

Konteyner ichida hamma yoziladigan fayl `/data` da turadi:

```text
/data/panel-data/     # panel bazasi, maxfiy kalit va admin paroli
/data/userbot.db      # suhbat tarixi
/data/state.json      # .ai on/off holati
/data/bot.log         # jurnal
```

Bu `DATA_DIR=/data` muhit o'zgaruvchisi va `./data:/data` volume orqali
ta'minlanadi. Konteyner o'chirilsa ham ma'lumot hostdagi `./data` da
qoladi.

## Tarmoq

Konteyner ichidagi server `API_HOST=0.0.0.0` ga bog'lanadi — faqat shundan
keyin `8765:8000` port uzatish ishlaydi. Hostda esa standart qiymat
`127.0.0.1` bo'lib qoladi: server faqat mahalliy mashinaga ochiq.

## Buyruqlar

```bash
docker build -t telegram-userbot:1.0 .

mkdir -p data                            # UID 1000 yoza olishi kerak
docker compose up -d api                 # http://127.0.0.1:8765/
docker compose --profile bot up -d       # userbot ham qo'shiladi
docker compose ps
docker compose logs -f api
docker compose down
```

Bitta konteynerni qo'lda ham ishga tushirish mumkin:

```bash
docker run --rm telegram-userbot:1.0 python -m app.main --check
docker run --rm --env-file .env -v "$PWD/data:/data" -p 127.0.0.1:8765:8000 telegram-userbot:1.0
```

## HEALTHCHECK

Obrazda `HEALTHCHECK` bor: har 30 soniyada `/health` ga so'rov yuboradi.
API ko'tarilmagan bo'lsa, `docker compose ps` holatni `unhealthy` deb
ko'rsatadi. `bot` xizmatida bu tekshiruv o'chirilgan (`healthcheck:
disable`), chunki uning HTTP interfeysi yo'q.

## Tekshirish

```bash
python scripts/check_docker.py       # bosqichlar, USER, port, volume
pytest -v tests/test_docker.py       # 17 test
```
