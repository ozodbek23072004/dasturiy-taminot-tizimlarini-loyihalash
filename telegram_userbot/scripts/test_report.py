"""Birlik va integratsion sinovlar hisoboti.

Bir buyruq bilan butun to'plamni ishga tushiradi va natijani jadval
ko'rinishida chiqaradi: nechta birlik, nechta integratsion test, nechta
o'tdi va kod qamrovi qancha.

    python scripts/test_report.py
    python scripts/test_report.py --check          # CI: 70% dan past bo'lsa xato
    python scripts/test_report.py --cov-min 80

Belgilash `pytest.ini` dagi `unit` va `integration` markerlariga tayanadi.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree

BASE = Path(__file__).resolve().parent.parent
LINE = "=" * 62
THIN = "-" * 62


def pytest_run(args: list[str]) -> subprocess.CompletedProcess:
    """pytest ni loyiha ildizidan ishga tushiradi."""
    return subprocess.run(
        [sys.executable, "-m", "pytest", *args],
        cwd=BASE,
        capture_output=True,
        text=True,
    )


def count_tests(marker: str) -> int:
    """Belgilangan marker bo'yicha testlar soni (faqat yig'iladi, ishlamaydi)."""
    result = pytest_run(["-q", "--collect-only", "-m", marker])
    # Chiqish: "124/130 tests collected (6 deselected)" yoki "6 tests collected".
    match = re.search(r"(\d+)(?:/\d+)? tests? collected", result.stdout)
    return int(match.group(1)) if match else 0


def run_suite(workdir: Path) -> tuple[ElementTree.Element, dict, subprocess.CompletedProcess]:
    """To'plamni ishga tushiradi, junit va qamrov natijasini qaytaradi."""
    junit = workdir / "junit.xml"
    coverage = workdir / "coverage.json"
    result = pytest_run(
        [
            "-q",
            f"--junitxml={junit}",
            "--cov=app",
            f"--cov-report=json:{coverage}",
        ]
    )
    suite = ElementTree.parse(junit).getroot().find("testsuite")
    return suite, json.loads(coverage.read_text(encoding="utf-8")), result


def by_file(suite: ElementTree.Element) -> dict[str, int]:
    """Testlarni fayl bo'yicha sanaydi."""
    counts: dict[str, int] = {}
    for case in suite.iter("testcase"):
        name = (case.get("classname") or "").replace(".", "/") + ".py"
        counts[name] = counts.get(name, 0) + 1
    return counts


def kind_of(name: str) -> str:
    """Fayl nomiga qarab turini aytadi."""
    return "integratsiya" if "test_integration" in name else "birlik"


def main() -> int:
    parser = argparse.ArgumentParser(description="Sinov hisoboti")
    parser.add_argument("--check", action="store_true",
                        help="muvaffaqiyatsizlik yoki past qamrovda xato qaytaradi")
    parser.add_argument("--cov-min", type=float, default=70.0,
                        help="qamrovning eng past chegarasi (foizda)")
    args = parser.parse_args()

    unit = count_tests("unit")
    integration = count_tests("integration")

    with tempfile.TemporaryDirectory() as tmp:
        suite, coverage, result = run_suite(Path(tmp))

    tests = int(suite.get("tests", 0))
    failures = int(suite.get("failures", 0))
    errors = int(suite.get("errors", 0))
    skipped = int(suite.get("skipped", 0))
    total = coverage["totals"]
    percent = total["percent_covered"]

    print("Birlik va integratsion sinovlar")
    print(LINE)
    print(f"  Birlik testlari      : {unit} ta")
    print(f"  Integratsion testlar : {integration} ta")
    print(f"  Jami                 : {tests} ta")
    print(THIN)
    print(f"  O'tdi                : {tests - failures - errors - skipped}")
    print(f"  Yiqildi              : {failures}")
    print(f"  Xato                 : {errors}")
    print(f"  O'tkazib yuborilgan  : {skipped}")
    print(THIN)
    print(
        f"  Qamrov               : {percent:.1f}%  "
        f"({total['covered_lines']}/{total['num_statements']} qator)"
    )
    print(THIN)
    print("  Fayllar bo'yicha:")
    for name, count in sorted(by_file(suite).items(), key=lambda item: (-item[1], item[0])):
        print(f"    {name:<32} {count:>3}  {kind_of(name)}")
    print(LINE)

    if failures or errors:
        print("  Ba'zi testlar yiqildi:\n")
        print(result.stdout[-1500:])
        print(LINE)

    ok = not failures and not errors and percent >= args.cov_min
    if ok:
        print(f"  Holat: YASHIL ✓  (qamrov chegarasi {args.cov_min:g}%)")
    else:
        print(f"  Holat: QIZIL ✗  (qamrov chegarasi {args.cov_min:g}%)")

    return 0 if ok or not args.check else 1


if __name__ == "__main__":
    sys.exit(main())