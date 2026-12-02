"""Holat adapteri — `state.json` fayli.

Port: app.ports.StateStore. `BotState` yadro obyekti bo'lib qoladi, bu
adapter esa uni diskka yozadi va o'qiydi.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.config import log
from app.domain.messages import BotState


class JsonStateStore:
    """BotState ni JSON faylga saqlaydi."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> BotState:
        """Fayldan holatni o'qiydi; fayl bo'lmasa — boshlang'ich holat."""
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return BotState()

        state = BotState(ai_enabled=bool(data.get("ai_enabled", True)))
        state.chat_off.update(int(x) for x in data.get("chat_off", []))
        log.info(
            "Holat yuklandi: global=%s, off-chatlar=%s",
            state.ai_enabled,
            len(state.chat_off),
        )
        return state

    def save(self, state: BotState) -> None:
        """Holatni faylga yozadi."""
        try:
            self.path.write_text(
                json.dumps(
                    {
                        "ai_enabled": state.ai_enabled,
                        "chat_off": sorted(state.chat_off),
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
        except OSError as exc:
            log.warning("Holatni saqlash imkoni yo'q: %s", exc)
