"""CI qadamlarini lokal bajarish.

GitHub Actions bilan bir xil tekshiruvlarni kompyuterda, tarmoqsiz
takrorlaydi. Shu tufayli xato push'dan oldin, bir necha soniyada ko'rinadi.

    python scripts/ci.py              # to'liq tekshiruv
    python scripts/ci.py --skip-docker
    python scripts/ci.py --verbose    # har bir qadam chiqishini ko'rsatadi
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PYTHON = sys.executable

# Workflow (`ci.yml`) bilan bir xil tartib: eng arzon tekshiruv birinchi.
STEPS: list[tuple[str, list[str]]] = [
    ("Kompilyatsiya", [PYTHON, "-m", "compileall", "-q", "app", "scripts", "tests"]),
    ("Hujjatlar", [PYTHON, "scripts/gen_docs.py", "--check"]),
    ("Sinovlar", [PYTHON, "scripts/test_report.py", "--check"]),
    ("Konteyner", [PYTHON, "scripts/check_docker.py"]),
]


def run_step(index: int, total: int, name: str, command: list[str],
             verbose: bool) -> bool:
    """Bitta qadamni bajaradi va muvaffaqiyatini qaytaradi."""
    print(f"[{index}/{total}] {name:<16} ... ", end="", flush=True)
    result = subprocess.run(command, cwd=BASE, capture_output=True, text=True)

    if result.returncode == 0:
        print("OK")
        if verbose:
            print(result.stdout.rstrip())
        return True

    print("XATO")
    print(result.stdout.rstrip())
    print(result.stderr.rstrip())
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Lokal CI tekshiruvi")
    parser.add_argument("--skip-docker", action="store_true",
                        help="konteyner qadamini o'tkazib yuboradi")
    parser.add_argument("--verbose", action="store_true",
                        help="har bir qadam chiqishini ko'rsatadi")
    args = parser.parse_args()

    steps = [
        step for step in STEPS
        if not (args.skip_docker and step[0] == "Konteyner")
    ]

    print("=" * 62)
    print("  CI — lokal tekshiruv")
    print("=" * 62)

    for index, (name, command) in enumerate(steps, 1):
        if not run_step(index, len(steps), name, command, args.verbose):
            print("=" * 62)
            print("  Holat: QIZIL ✗")
            return 1

    print("=" * 62)
    print("  Holat: YASHIL ✓")
    return 0


if __name__ == "__main__":
    sys.exit(main())