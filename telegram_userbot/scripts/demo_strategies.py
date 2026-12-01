"""Bir xil matn — uch xil bo'laklash andozasi (L5 demosi).

    python scripts/demo_strategies.py

Andozani almashtirish uchun `GenerateReply` ni qayta yozish shart emas:
unga boshqa `SplitStrategy` beriladi, xolos.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.domain.splitting import ParagraphSplit, SmartSplit, WholeReply

TEXT = (
    "Bugun ertalab darsga bordim. Keyin kutubxonada ikki soat ishladim.\n\n"
    "Kechqurun do'stlar bilan choy ichdik. Ertaga rejam hali aniq emas."
)

STRATEGIES = [
    ("whole", WholeReply()),
    ("smart", SmartSplit(soft_limit=50)),
    ("paragraph", ParagraphSplit()),
]


def shorten(text: str, limit: int = 58) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 3] + "..."


def main() -> None:
    print("BIR MATN — UCH XIL BO'LAKLASH ANDOZASI")
    print("=" * 74)
    print(f"Matn: {len(TEXT)} belgi, {TEXT.count(chr(10) * 2) + 1} paragraf")
    print("-" * 74)

    for name, strategy in STRATEGIES:
        parts = strategy.split(TEXT)
        print(f"{name:<10} → {len(parts)} bo'lak")
        for index, part in enumerate(parts, 1):
            print(f"   {index}. {shorten(part)}")
        print()


if __name__ == "__main__":
    main()
