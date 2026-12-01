"""Suhbat xotirasi va doimiy holat.

Bu modul dasturning "xotirasi": har bir foydalanuvchi bilan oxirgi
HISTORY_SIZE ta xabar, debounce uchun vaqtinchalik matnlar va `.ai off`
holati (state.json faylida saqlanadi).
"""

from __future__ import annotations

import asyncio
import json
import time
from collections import defaultdict, deque
from typing import Deque, Dict, List, Set

from app.config import HISTORY_SIZE, STATE_FILE, log

# ── Suhbat xotirasi ──────────────────────────────────────────────────────────
history: Dict[int, Deque[dict]] = defaultdict(lambda: deque(maxlen=HISTORY_SIZE))
pending: Dict[int, List[str]] = defaultdict(list)      # debounce paytida yig'ilgan matnlar
last_msg: Dict[int, int] = {}
last_activity: Dict[int, float] = {}
locks: Dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)

# ── Holat ────────────────────────────────────────────────────────────────────
chat_off: Set[int] = set()
ai_enabled: bool = True
system_prompt: str = ""
me_name: str = ""
started_at: float = time.time()
stats = {"received": 0, "answered": 0, "skipped": 0, "errors": 0}


def ai_active(chat_id: int) -> bool:
    """Umumiy holat ham, shu chat uchun ham AI yoqilgan bo'lishi kerak."""
    return ai_enabled and chat_id not in chat_off


def set_enabled(value: bool) -> None:
    global ai_enabled
    ai_enabled = value


def toggle_chat(chat_id: int, enabled: bool) -> None:
    """Bitta chat uchun AI ni yoqish/o'chirish."""
    if enabled:
        chat_off.discard(chat_id)
    else:
        chat_off.add(chat_id)


def remember(user_id: int, user_text: str, assistant_text: str) -> None:
    """Suhbat tarixiga so'rov va javobni qo'shadi."""
    history[user_id].append({"role": "user", "content": user_text})
    history[user_id].append({"role": "assistant", "content": assistant_text})
    last_activity[user_id] = time.time()


def forget(chat_id: int) -> None:
    """Bitta chat xotirasini tozalaydi (`.clear` buyrug'i)."""
    history.pop(chat_id, None)
    pending.pop(chat_id, None)


def cleanup_stale(ttl: int) -> int:
    """TTL dan eski suhbatlarni o'chiradi. Tozalangan chatlar sonini qaytaradi."""
    now = time.time()
    stale = [u for u, t in last_activity.items() if now - t > ttl]
    for user_id in stale:
        history.pop(user_id, None)
        last_activity.pop(user_id, None)
        last_msg.pop(user_id, None)
        pending.pop(user_id, None)
    return len(stale)


# ── state.json ───────────────────────────────────────────────────────────────
def load_state() -> None:
    global ai_enabled
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        ai_enabled = bool(data.get("ai_enabled", True))
        chat_off.update(int(x) for x in data.get("chat_off", []))
        log.info("Holat yuklandi: global=%s, off-chatlar=%s", ai_enabled, len(chat_off))
    except (OSError, ValueError):
        pass


def save_state() -> None:
    try:
        STATE_FILE.write_text(
            json.dumps(
                {"ai_enabled": ai_enabled, "chat_off": sorted(chat_off)},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    except OSError as exc:
        log.warning("Holatni saqlash imkoni yo'q: %s", exc)
