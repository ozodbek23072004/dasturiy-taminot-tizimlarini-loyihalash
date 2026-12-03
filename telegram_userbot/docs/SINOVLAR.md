# Sinovlar

Loyiha ikki qavatli sinovdan o'tadi: **birlik** testlari qismlarni alohida,
**integratsion** testlar esa ularning birgalikdagi ishini tekshiradi.

## Piramida

| Qavat | Soni | Nima tekshiriladi |
|---|---|---|
| Birlik | 162 | domen qoidalari, use case'lar, adapterlar, API yo'llari, Docker |
| Integratsiya | 9 | butun oqim: xabar → AI → yuborish → SQLite → metrika |
| **Jami** | **171** | kod qamrovi 77.1% |

Testlar `pytest.ini` dagi `unit` va `integration` markerlari bilan ajratiladi.
Belgilanmagan test avtomatik `unit` hisoblanadi (`tests/conftest.py`).

## Buyruqlar

```bash
pytest -q                       # hammasi
pytest -q -m unit               # faqat birlik
pytest -q -m integration        # faqat integratsiya
pytest -v tests/test_integration.py
```

Har bir test izolyatsiya qilingan: baza va holat `tmp_path` da yaratiladi,
AI — demo provayder, yuboruvchi — soxta (`FakeSender`). Tarmoq kerak emas.

## Hisobot

`scripts/test_report.py` hammasini bir marta ishga tushirib, jadval chiqaradi:

```bash
python scripts/test_report.py            # ko'rinish
python scripts/test_report.py --check    # CI: qizil bo'lsa 1 qaytaradi
python scripts/test_report.py --cov-min 80
```

Chiqishda birlik/integratsion soni, o'tgan va yiqilgan testlar, kod qamrovi
va fayllar bo'yicha taqsimot ko'rsatiladi. Qamrov `pytest-cov` orqali
o'lchanadi.

## Integratsion stsenariylar

| Test | Nimani isbotlaydi |
|---|---|
| `test_full_flow_delivers_and_saves_history` | to'liq oqim ishlaydi va tarix yoziladi |
| `test_events_fire_in_order` | hodisalar tartib bilan e'lon qilinadi |
| `test_history_survives_new_container` | yangi jarayon eski tarixni o'qiydi |
| `test_disabled_state_persists_across_restart` | `.ai off` restartdan keyin saqlanadi |
| `test_limit_blocks_second_reply` | limit javobni to'xtatadi va sabab e'lon qilinadi |
| `test_api_and_container_share_the_same_history` | REST API va yadro bitta bazani ko'radi |

## Testlar topgan xatolar

- **Thread xatosi** — FastAPI ning sinxron yo'llari threadpool'da ishlaydi,
  SQLite ulanishi esa boshqa thread'da ochilgan edi. `connect()` endi
  `check_same_thread=False` bilan ulanadi.
- **Holat yo'li** — `build_state_store` standart yo'lni import paytida
  bog'lab qo'yardi, testda almashtirib bo'lmasdi. Endi yo'l chaqiruv paytida
  hal qilinadi.

## Yangi test qo'shish

1. `tests/` ichida `test_*.py` fayl yarating.
2. Integratsion bo'lsa — `pytestmark = pytest.mark.integration` qo'ying.
3. Umumiy fixture'lar `tests/conftest.py` da: `fast_settings`, `container`,
   `fake_sender`, `message`.
4. `python scripts/test_report.py --check` yashil bo'lishi kerak.