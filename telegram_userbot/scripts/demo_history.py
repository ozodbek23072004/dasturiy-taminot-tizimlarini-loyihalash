"""Repository andozasi: bitta interfeys — ikki xil saqlash (L5 demosi).

    python scripts/demo_history.py

`MemoryHistory` va `JsonHistory` bir xil `HistoryStore` portini bajaradi,
shuning uchun ularni almashtirish uchun qolgan kod o'zgarmaydi.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.adapters.json_history import JsonHistory
from app.adapters.memory_history import MemoryHistory


def fill(repo) -> None:
    """Ikkala saqlash usuliga bir xil ma'lumot yozamiz."""
    repo.append(1, "salom", "salom, qalaysan?")


def main() -> None:
    print("REPOSITORY — BITTA INTERFEYS, IKKI XIL SAQLASH")
    print("=" * 62)

    memory = MemoryHistory(size=12)
    fill(memory)
    print(f"memory → {type(memory).__name__}")
    print(f"  append() → get(): {len(memory.get(1))} ta xabar")
    print(f"  qayta yasaldi   : {len(MemoryHistory(size=12).get(1))} ta xabar (RAM)")

    path = Path(tempfile.gettempdir()) / "userbot_history_demo.json"
    path.unlink(missing_ok=True)

    disk = JsonHistory(path, size=12)
    fill(disk)
    print()
    print(f"json   → {type(disk).__name__}")
    print(f"  append() → get(): {len(disk.get(1))} ta xabar")
    print(f"  qayta yasaldi   : {len(JsonHistory(path, size=12).get(1))} ta xabar (fayldan)")
    print("=" * 62)

    path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
