"""AI provayder bilan ishlash.

Bir nechta API kalit qo'llab-quvvatlanadi: kalit ishlamay qolsa (401/429),
u vaqtincha "sovutiladi" va so'rov keyingi kalitga o'tadi. Shu tufayli
bitta kalit tugaganda bot butunlay to'xtab qolmaydi.
"""

from __future__ import annotations

import asyncio
import time
from datetime import datetime

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    AuthenticationError,
    BadRequestError,
    RateLimitError,
)

from app.config import (
    AI_BASE_URL,
    AI_KEYS,
    AI_MODEL,
    AI_TIMEOUT,
    TZ_NAME,
    log,
)

# ── Mijozlar va kalitlar holati ──────────────────────────────────────────────
_clients = [
    AsyncOpenAI(api_key=key, base_url=AI_BASE_URL, timeout=AI_TIMEOUT)
    for key in AI_KEYS
]
_current = 0
_blocked_until: dict[int, float] = {}      # kalit raqami -> shu vaqtgacha ishlatilmaydi
_penalties_ok = True                       # provayder penalty parametrlarini qabul qiladimi

# Qaysi xatolarda kalitni almashtirish kerak
_KEY_ERRORS = (AuthenticationError, RateLimitError)


async def _request(messages: list[dict]) -> str:
    """Bitta so'rovni bajaradi (qayta urinishsiz)."""
    global _penalties_ok

    kwargs: dict = {
        "model": AI_MODEL,
        "messages": messages,
        "temperature": 0.85,
        "max_tokens": 300,
    }
    if _penalties_ok:
        kwargs["presence_penalty"] = 0.4
        kwargs["frequency_penalty"] = 0.4

    try:
        response = await _clients[_current].chat.completions.create(**kwargs)
    except BadRequestError:
        # Ba'zi provayderlar (masalan Gemini) penalty parametrlarini bilmaydi
        if not _penalties_ok:
            raise
        _penalties_ok = False
        log.info("Provayder penalty parametrlarini qabul qilmadi — o'chirib qayta so'raymiz")
        kwargs.pop("presence_penalty", None)
        kwargs.pop("frequency_penalty", None)
        response = await _clients[_current].chat.completions.create(**kwargs)

    return (response.choices[0].message.content or "").strip()


async def ask_ai(messages: list[dict]) -> str:
    """AI javobi.

    Kvota yoki avtorizatsiya xatosida keyingi kalitga o'tadi, tarmoq
    xatosida esa kutib qayta urinadi.
    """
    global _current

    if not _clients:
        raise RuntimeError("AI_API_KEY ko'rsatilmagan.")

    total = len(_clients)
    last_error: Exception | None = None

    for attempt in range(total * 2):
        now = time.monotonic()
        candidates = [i for i in range(total) if _blocked_until.get(i, 0) <= now]
        if not candidates:
            wait = min(_blocked_until.values()) - now
            log.warning("Barcha AI kalitlar sovutishda, %.0f s kutamiz", max(wait, 1))
            await asyncio.sleep(max(wait, 1))
            continue

        if _current not in candidates:
            _current = candidates[0]

        try:
            return await _request(messages)
        except (APITimeoutError, APIConnectionError) as exc:
            last_error = exc
            delay = min(0.8 * (attempt + 1), 4)
            log.warning("AI tarmoq xatosi (%s) — %.1f s dan keyin qayta",
                        type(exc).__name__, delay)
            await asyncio.sleep(delay)
        except _KEY_ERRORS as exc:
            last_error = exc
            # 429 bo'lsa 60 s, 401/403 bo'lsa 1 soat sovutamiz
            cooldown = 60 if isinstance(exc, RateLimitError) else 3600
            _blocked_until[_current] = time.monotonic() + cooldown
            log.warning("AI kalit #%s ishlamadi (%s) — %s s sovutish",
                        _current + 1, type(exc).__name__, cooldown)
            _current = (_current + 1) % total
        except APIStatusError as exc:
            last_error = exc
            if exc.status_code in (401, 402, 403, 429, 503):
                cooldown = 60 if exc.status_code == 429 else 1800
                _blocked_until[_current] = time.monotonic() + cooldown
                log.warning("AI kalit #%s: HTTP %s — keyingi kalit",
                            _current + 1, exc.status_code)
                _current = (_current + 1) % total
            else:
                log.warning("AI HTTP %s — qayta urinamiz", exc.status_code)
                await asyncio.sleep(1.5)
        except Exception as exc:  # noqa: BLE001 — dastur to'xtab qolmasin
            last_error = exc
            log.error("AI kutilmagan xato: %s", exc)
            break

    raise last_error if last_error else RuntimeError("AI javob bermadi.")


def build_system_prompt(name: str) -> str:
    """Tizim ko'rsatmasi: bot emas, oddiy odam bo'lib yozish qoidalari."""
    try:
        from zoneinfo import ZoneInfo

        now = datetime.now(ZoneInfo(TZ_NAME))
        clock = f"{now:%H:%M}, {now:%A}"
    except Exception:  # noqa: BLE001 — vaqt zonasini olmasa ham ishlayveradi
        clock = datetime.now().strftime("%H:%M")

    return (
        f"Sen {name}san — Telegram'dagi oddiy odam, do'stlaring va tanishlaring bilan "
        f"shu akkauntdan yozishyapsan. Hozirgi vaqt: {clock}.\n\n"
        "Uslub qoidalari (qat'iy amal qil):\n"
        "- Qisqa yoz. Ko'p hollarda 1 gap, ba'zan 2-3 qisqa gap. Katta paragraf yozma.\n"
        "- Robotga o'xshash shablonlardan qoch: 'Assalomu alaykum, qanday yordam bera olaman?' "
        "kabi jumlalar YOZMA.\n"
        "- Har safar salomlashma. Suhbat o'rtasida bo'lsang — to'g'ridan-to'g'ri gapga o't.\n"
        "- Har javobda savol berish shart emas. Ba'zan qisqa 'ha', 'xo'p', 'mayli', 'ok' yetarli.\n"
        "- Markdown ishlatma: **qalin**, ro'yxat, sarlavha, `kod` — hech qanday. Faqat oddiy matn.\n"
        "- Emoji juda kam, o'rinli bo'lsa bittagina.\n"
        "- Suhbatdosh qaysi tilda yozsa, o'sha tilda javob ber. O'zbekcha bo'lsa — jonli, "
        "so'zlashuv tilida, 'sen' deb.\n"
        "- Bilmasang — to'qib chiqarma. 'Bilmayman' deb ayt yoki mavzuni o'zgartir.\n"
        "- O'zingni sun'iy intellekt yoki bot deb tanishtirma.\n"
        "- Takrorlanma: oldingi javoblaringdagi iboralarni qayta ishlatma."
    )
