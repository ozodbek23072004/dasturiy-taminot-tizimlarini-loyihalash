"""Monitoring demosi — ko'rsatkichlarni yig'ish va chiqarish.

Ilova xotirada yasaladi, bir nechta so'rov yuboriladi. Har bir so'rov
jurnalga tushadi, so'ng `/metrics` javobi Prometheus formatida chop
etiladi. Server ham, tarmoq ham kerak emas.

    python scripts/demo_metrics.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from app.config import Settings, log

# Import paytida (holat yuklanishida) chiqadigan loglarni o'chiramiz.
log.setLevel("ERROR")

from fastapi.testclient import TestClient  # noqa: E402

from app.api.app import create_app  # noqa: E402

CHAT = 11
LINE = "=" * 64


class Collector(logging.Handler):
    """Log yozuvlarini konsolga chiqarmasdan yig'adi."""

    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        """Yozuvni ro'yxatga qo'shadi."""
        self.lines.append(self.format(record))


def main() -> None:
    """So'rovlarni yuborib, jurnal va ko'rsatkichlarni chiqaradi."""
    settings = Settings(
        ai_provider="demo",
        history_backend="memory",
        max_rpm=100,
        max_rph=1000,
        deliver_gap_min=0.0,
        deliver_gap_max=0.0,
        reply_to_chance=0.0,
    )
    # Ilova yasalishida chiqadigan boshlang'ich loglar jadvalni buzmasin.
    log.setLevel("ERROR")
    client = TestClient(create_app(settings))
    log.setLevel("INFO")

    # Jurnalni yig'ish uchun konsol ishlovchilarini vaqtincha olib turamiz.
    saved = list(log.handlers)
    for handler in saved:
        log.removeHandler(handler)
    collector = Collector()
    collector.setFormatter(logging.Formatter("%(levelname)-7s | %(message)s"))
    log.addHandler(collector)

    calls = [
        ("GET", "/health", None),
        ("GET", "/chats", None),
        ("POST", f"/chats/{CHAT}/messages", {"text": "Salom, nima gap?"}),
        ("GET", "/chats", None),
        ("GET", "/nope", None),
    ]

    print(LINE)
    print("  Monitoring demosi — so'rovlar")
    print(LINE)
    for method, path, body in calls:
        response = client.request(method, path, json=body)
        print(f"  {method:<5} {path:<26} → {response.status_code}")

    metrics_text = client.get("/metrics").text.rstrip()

    log.removeHandler(collector)
    for handler in saved:
        log.addHandler(handler)

    print()
    print(LINE)
    print("  Jurnal (INFO)")
    print(LINE)
    for line in collector.lines:
        print("   ", line)

    print()
    print(LINE)
    print("  /metrics — Prometheus formati")
    print(LINE)
    print(metrics_text)
    print(LINE)


if __name__ == "__main__":
    main()