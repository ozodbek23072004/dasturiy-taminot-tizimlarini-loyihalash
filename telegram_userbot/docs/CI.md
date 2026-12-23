# Uzluksiz integratsiya (CI)

Har bir push va pull request avtomatik tekshiriladi: testlar, hujjatlar
va konteyner konfiguratsiyasi. Yashil bo'lmagan o'zgarish `main` ga
tushmasligi kerak.

## Workflow

Fayl: [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml).

| Sozlama | Qiymat |
|---|---|
| Trigger | `push` va `pull_request` (`main`, `develop`) |
| Ish nomi | `tekshiruv`, so‘ng faqat `main` push uchun `deploy` |
| Runner | `ubuntu-latest` |
| Python | 3.12 (matritsa) |
| Bekor qilish | Faol `main` yangilanishi tugaguncha keyingisi kutadi |

## Qadamlar

| Qadam | Buyruq | Nimani tekshiradi |
|---|---|---|
| O'rnatish | `pip install -r requirements-dev.txt` | Python va kesh (`setup-python`) |
| Sinovlar | `python scripts/test_report.py --check` | Barcha testlar va kamida 70% qamrov |
| Hujjatlar | `python scripts/gen_docs.py --check` | hujjat koddan orqada emas |
| Konteyner | `python scripts/check_docker.py` | Dockerfile va compose |

## Serfayz VPS

`deploy` faqat `main` ga push qilinganda va `tekshiruv` muvaffaqiyatli tugaganda boshlanadi. GitHub dagi `serfayz` muhitida faqat `main` branch ruxsat etilgan. SSH uchun `SERFAYZ_DEPLOY_KEY`, `SERFAYZ_TARGET` va `SERFAYZ_HOST_KEY` sirlari shu muhitda saqlanadi.

Serverda alohida SSH kalitiga `restrict` va majburiy buyruq orqali [deploy_main.sh](../scripts/deploy_main.sh) biriktirilgan. Bu fayl serverdagi `~/apps/telegram-userbot/deploy-main.sh` nusxasidir. Kirish nuqtasini o‘zgartirish uchun nusxani administrator yangilaydi. Skript GitHub dan ochiq repozitoriyning `main` branchini oladi. SHA tekshiruvdan o‘tgan commit bilan bir xil bo‘lsa, aynan shu commitdagi [deploy_remote.sh](../scripts/deploy_remote.sh) ishlaydi. So‘nggi muvaffaqiyatli GitHub deploy SHA si serverda `.deployed-commit` ga yoziladi.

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