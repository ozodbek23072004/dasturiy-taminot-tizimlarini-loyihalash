# Uzluksiz integratsiya (CI)

Har bir push va pull request avtomatik tekshiriladi: testlar, hujjatlar
va konteyner konfiguratsiyasi. Yashil bo'lmagan o'zgarish `main` ga
tushmasligi kerak.

## Workflow

Fayl: [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml).

| Sozlama | Qiymat |
|---|---|
| Trigger | `push` va `pull_request` (`main`, `develop`) |
| Ish nomi | `tekshiruv` |
| Runner | `ubuntu-latest` |
| Python | 3.12 (matritsa) |
| Bekor qilish | yangi push eskisini to'xtatadi (`concurrency`) |

## Qadamlar

| Qadam | Buyruq | Nimani tekshiradi |
|---|---|---|
| O'rnatish | `pip install -r requirements-dev.txt` | Python va kesh (`setup-python`) |
| Sinovlar | `python scripts/test_report.py --check` | 143 test va 70% qamrov |
| Hujjatlar | `python scripts/gen_docs.py --check` | hujjat koddan orqada emas |
| Konteyner | `python scripts/check_docker.py` | Dockerfile va compose |

Qadamlar arzondan qimmatga qarab tartiblangan: kompilyatsiya va hujjat
testlardan oldin yiqilsa, vaqt tejaladi.

## Lokal takrorlash

CI ni kutmasdan, xuddi shu tekshiruvlarni kompyuterda bajarish mumkin:

```bash
cd telegram_userbot
python scripts/ci.py                 # to'liq
python scripts/ci.py --skip-docker   # Docker kerak bo'lmaganda
python scripts/ci.py --verbose       # har bir qadam chiqishi bilan
```

`scripts/ci.py` dagi `STEPS` ro'yxati workflow bilan bir xil tartibda
turadi — `tests/test_ci.py` ikkalasi mos kelishini tekshiradi.

## Natija qanday ko'rinadi

```text
==============================================================
  CI — lokal tekshiruv
==============================================================
[1/4] Kompilyatsiya    ... OK
[2/4] Hujjatlar        ... OK
[3/4] Sinovlar         ... OK
[4/4] Konteyner        ... OK
==============================================================
  Holat: YASHIL ✓
```

## Branch himoyasi

GitHub'da `main` uchun tavsiya etiladi:

- **Require status checks** — `tekshiruv` yashil bo'lmasa merge bloklanadi.
- **Require pull request** — to'g'ridan-to'g'ri push taqiqlanadi.
- **Require branches to be up to date** — merge oldidan qayta tekshiruv.

Workflow faqat o'qiydi (`permissions: contents: read`), shuning uchun
token ortiqcha huquqqa ega emas.