"""Kompleks integratsiya demosi — butun tizim birgalikda.

Tizim haqiqiy bajarilishlar bilan yasaladi (demo AI, SQLite tarix, API
kalitlari), so'ng butun oqim boshdan-oxir o'tkaziladi: xabar qabul qilish,
javob tayyorlash, tarixga yozish, hodisalar, metrika va vakolatlar.
Oxirida loyiha bo'yicha yakuniy jadval chiqadi.

Server ham, tarmoq ham kerak emas:

    python scripts/demo_final.py
"""

from __future__ import annotations

import ast
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import app.factories as factories  # noqa: E402
from app.config import Settings, log  # noqa: E402

# Ilova yasalishidagi boshlang'ich loglar jadvalni buzmasin.
log.setLevel("ERROR")

from fastapi.testclient import TestClient  # noqa: E402

from app.api.app import create_app  # noqa: E402

CHAT = 11
LINE = "=" * 62
THIN = "-" * 62
KEYS = (("admin-9f2c", "admin"), ("operator-7c21", "operator"))
PACKAGES = ("domain", "ports", "usecases", "adapters", "api", "db",
            "events", "monitoring")


def module_counts() -> dict[str, int]:
    """Har bir paketdagi modullar soni (`__init__` dan tashqari)."""
    counts = {}
    for name in PACKAGES:
        folder = BASE / "app" / name
        counts[name] = sum(
            1 for path in folder.glob("*.py") if path.name != "__init__.py"
        )
    return counts


def test_functions() -> tuple[int, int]:
    """Test fayllari va test funksiyalari soni."""
    files = sorted((BASE / "tests").glob("test_*.py"))
    total = 0
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        total += sum(
            1
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name.startswith("test_")
        )
    return len(files), total


def call(client: TestClient, method: str, path: str, key: str = "") -> int:
    """So'rovni yuborib HTTP kodini qaytaradi."""
    headers = {"X-API-Key": key} if key else {}
    body = {"text": "Bugun darslar qanday o'tdi?"} if method == "POST" else None
    return client.request(method, path, headers=headers, json=body).status_code


def main() -> None:
    """Butun tizimni boshdan-oxir o'tkazib, natijalarni chiqaradi."""
    workspace = tempfile.mkdtemp(prefix="userbot-final-")
    factories.DB_FILE = Path(workspace) / "userbot.db"
    factories.STATE_FILE = Path(workspace) / "state.json"

    settings = Settings(
        ai_provider="demo",
        history_backend="sqlite",
        max_rpm=100,
        max_rph=1000,
        deliver_gap_min=0.0,
        deliver_gap_max=0.0,
        reply_to_chance=0.0,
        debounce=0.0,
        api_keys=KEYS,
    )
    client = TestClient(create_app(settings))
    operator = "operator-7c21"
    admin = "admin-9f2c"

    print(LINE)
    print("  Kompleks integratsiya — butun oqim")
    print(LINE)

    flow = [
        ("GET", "/health", "", "ochiq"),
        ("GET", "/chats", "", "kalitsiz"),
        ("GET", "/chats", operator, "operator"),
        ("POST", f"/chats/{CHAT}/messages", operator, "operator"),
        ("GET", f"/chats/{CHAT}/messages", operator, "operator"),
    ]
    for method, path, key, label in flow:
        code = call(client, method, path, key)
        print(f"  {method:<6} {path:<24} {label:<10} -> {code}")

    history = client.get(
        f"/chats/{CHAT}/messages", headers={"X-API-Key": operator}
    ).json()
    metrics = client.get("/metrics").text

    # Vakolatlar: tozalash faqat adminga ruxsat.
    print(f"  {'DELETE':<6} /chats/11                operator   -> "
          f"{call(client, 'DELETE', f'/chats/{CHAT}', operator)}")
    print(f"  {'DELETE':<6} /chats/11                admin      -> "
          f"{call(client, 'DELETE', f'/chats/{CHAT}', admin)}")

    print()
    print(LINE)
    print("  Ichki qismlar birgalikda")
    print(LINE)
    print(f"  Tarixga yozilgan xabarlar : {len(history)}")
    print(f"  201 so'rovlar             : "
          f"{'userbot_http_requests_total{method=\"POST\",status=\"201\"}' in metrics}")
    print(f"  ReplyDelivered hodisasi   : "
          f"{'userbot_events_total{event=\"ReplyDelivered\"}' in metrics}")
    print(f"  uptime ko'rsatkichi       : "
          f"{'userbot_uptime_seconds' in metrics}")

    packages = module_counts()
    files, functions = test_functions()
    endpoints = len(create_app(settings).openapi()["paths"])
    docs = len(list((BASE / "docs").glob("*.md"))) + 1

    print()
    print(LINE)
    print("  Yakuniy natijalar")
    print(LINE)
    print(f"  Paketlar            : {len(PACKAGES)} ta "
          f"({sum(packages.values())} modul)")
    print(f"  REST yo'llari       : {endpoints} ta")
    print(f"  Hujjatlar           : {docs} ta")
    print(f"  Test fayllari       : {files} ta ({functions} funksiya)")
    print(f"  Holat               : tayyor ✓")
    print(LINE)
    print("  To'liq tekshiruv: python scripts/test_report.py --check")


if __name__ == "__main__":
    main()
