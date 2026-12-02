"""Dockerfile va compose fayllarini tekshiradi.

Skript daemon'siz ham ishlaydi: Dockerfile oddiy matn sifatida o'qiladi,
compose esa `docker compose config` orqali (u ham faqat klientda
hisoblanadi) tekshiriladi.

    python scripts/check_docker.py
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DOCKERFILE = BASE / "Dockerfile"
DOCKERIGNORE = BASE / ".dockerignore"
COMPOSE = BASE / "docker-compose.yml"

SECRETS = {".env", "*.session", "*.session-journal"}


def stages(text: str) -> list[tuple[str, str]]:
    """Dockerfile'dagi `FROM` bosqichlari: (obraz, alias)."""
    return [
        (image, alias or f"stage{index + 1}")
        for index, (image, alias) in enumerate(
            re.findall(r"^FROM\s+(\S+)(?:\s+[Aa][Ss]\s+(\w+))?", text, re.MULTILINE)
        )
    ]


def instruction(text: str, name: str) -> str | None:
    """Bitta ko'rsatmaning qiymati (masalan, `USER bot` → `bot`)."""
    match = re.search(rf"^{name}\s+(.+)$", text, re.MULTILINE | re.IGNORECASE)
    return match.group(1).strip() if match else None


def _short(path: str | None) -> str:
    """Uzun yo'lni loyihaga nisbatan qisqartiradi."""
    if not path:
        return "—"
    try:
        return f"./{Path(path).relative_to(BASE)}"
    except ValueError:
        return path


def compose_config() -> dict | None:
    """`docker compose config` natijasi (docker bo'lmasa — None)."""
    if not shutil.which("docker") or not COMPOSE.exists():
        return None
    result = subprocess.run(
        ["docker", "compose", "--profile", "bot", "config", "--format", "json"],
        cwd=BASE,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    return json.loads(result.stdout)


def check() -> list[str]:
    """Topilgan muammolar ro'yxati (bo'sh bo'lsa — hammasi joyida)."""
    problems: list[str] = []
    text = DOCKERFILE.read_text(encoding="utf-8")

    found = stages(text)
    if len(found) < 2:
        problems.append("Dockerfile kamida ikki bosqichli bo'lishi kerak")

    user = (instruction(text, "USER") or "").lower()
    if user in {"", "root", "0"}:
        problems.append("runtime bosqichida root bo'lmagan USER kerak")

    if not re.search(r"^HEALTHCHECK\s", text, re.MULTILINE):
        problems.append("HEALTHCHECK yo'q")

    ignore = DOCKERIGNORE.read_text(encoding="utf-8") if DOCKERIGNORE.exists() else ""
    for secret in SECRETS:
        if secret not in ignore:
            problems.append(f".dockerignore ichida {secret} yo'q")

    config = compose_config()
    if config is None:
        return problems

    services = config.get("services", {})
    for name in ("api", "bot"):
        if name not in services:
            problems.append(f"compose ichida {name} xizmati yo'q")
            continue
        service = services[name]
        if not service.get("image"):
            problems.append(f"{name}: image ko'rsatilmagan")
        if not service.get("volumes"):
            problems.append(f"{name}: ./data volume yo'q")

    if "8765:8000" not in services.get("api", {}).get("ports", [{}])[0].get("published", ""):
        api_ports = services.get("api", {}).get("ports") or []
        if not any(str(port.get("published")) == "8765" for port in api_ports):
            problems.append("api: 8765 porti e'lon qilinmagan")

    return problems


def main() -> int:
    text = DOCKERFILE.read_text(encoding="utf-8")
    found = stages(text)
    ignore_lines = [
        line for line in DOCKERIGNORE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]

    print("Dockerfile")
    print("=" * 62)
    for index, (image, alias) in enumerate(found, 1):
        print(f"  {index}. {image:<18} → {alias}")
    print(f"  USER        : {instruction(text, 'USER')}")
    print(f"  EXPOSE      : {instruction(text, 'EXPOSE')}")
    print(f"  CMD         : {instruction(text, 'CMD')}")
    print(f"  HEALTHCHECK : {'bor' if 'HEALTHCHECK' in text else 'yo‘q'}")
    print(f"  dockerignore: {len(ignore_lines)} ta qoida")

    config = compose_config()
    if config is None:
        print("\ndocker compose topilmadi — compose tekshirilmadi.")
    else:
        print("\ndocker-compose.yml")
        print("=" * 62)
        for name, service in config["services"].items():
            ports = ", ".join(
                f"{port.get('published')}:{port.get('target')}"
                for port in service.get("ports", [])
            ) or "—"
            volumes = ", ".join(
                f"{_short(vol.get('source'))}:{vol.get('target')}"
                for vol in service.get("volumes", [])
            ) or "—"
            print(f"  {name:<5} image={service.get('image')}")
            print(f"        port={ports}  volume={volumes}")
            print(f"        profiles={service.get('profiles', ['—'])}")

    problems = check()
    print("=" * 62)
    if problems:
        print("Muammolar:")
        for problem in problems:
            print(f"  ✗ {problem}")
        return 1
    print("Tekshiruv: hammasi joyida ✓")
    return 0


if __name__ == "__main__":
    sys.exit(main())