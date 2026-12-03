"""Hujjatlar uchun testlar — hujjat koddan orqada qolmasligini tekshiradi.

Bu testlar ikki narsani kafolatlaydi:

1. `app/` dagi har bir ommaviy modul, sinf va funksiya tavsiflangan.
2. `docs/` dagi fayllar kodning hozirgi holatidan yasalgan (eski emas).
"""

import ast
import json
import re
from pathlib import Path

import pytest

from scripts.gen_docs import (
    APP_DIR,
    BASE_DIR,
    DOCS_DIR,
    check_docs,
    openapi_schema,
)

REQUIRED_DOCS = (
    "API.md",
    "MODULLAR.md",
    "ARXITEKTURA.md",
    "QOLLANMA.md",
    "BAZA.md",
    "HODISALAR.md",
    "KONTEYNER.md",
    "SINOVLAR.md",
    "CI.md",
    "AUTENTIFIKATSIYA.md",
    "MONITORING.md",
    "NATIJALAR.md",
    "openapi.json",
)


def public_definitions():
    """`app/` dagi ommaviy modul, sinf va funksiyalar ro'yxati."""
    found = []
    for path in sorted(APP_DIR.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        rel = path.relative_to(BASE_DIR).as_posix()
        found.append((f"{rel} (modul)", tree))
        for node in ast.walk(tree):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("_"):
                    continue
                found.append((f"{rel}:{node.name}", node))
    return found


def test_every_public_definition_is_documented():
    missing = [
        name for name, node in public_definitions() if not ast.get_docstring(node)
    ]
    assert missing == [], "docstring yo'q: " + ", ".join(missing)


def test_required_docs_exist():
    for name in REQUIRED_DOCS:
        path = DOCS_DIR / name
        assert path.exists(), f"{name} yo'q"
        assert path.stat().st_size > 0, f"{name} bo'sh"


def test_generated_docs_match_the_code():
    """Hujjat qo'lda tahrirlangan yoki koddan orqada qolgan bo'lsa — yiqiladi."""
    assert check_docs() == [], "python scripts/gen_docs.py ni ishga tushiring"


def test_api_reference_covers_every_route():
    schema = openapi_schema()
    api_md = (DOCS_DIR / "API.md").read_text(encoding="utf-8")

    for path, methods in schema["paths"].items():
        for method, spec in methods.items():
            assert f"`{method.upper()} {path}`" in api_md
            assert spec["summary"] in api_md


def test_api_reference_covers_every_model():
    schema = openapi_schema()
    api_md = (DOCS_DIR / "API.md").read_text(encoding="utf-8")

    for name in schema["components"]["schemas"]:
        if "Validation" in name:
            continue
        assert f"`{name}`" in api_md, f"{name} modeli tavsiflanmagan"


def test_openapi_contract_is_valid_json():
    contract = json.loads((DOCS_DIR / "openapi.json").read_text(encoding="utf-8"))

    assert contract["openapi"].startswith("3.")
    assert contract["info"]["title"].startswith("Telegram AI Userbot")
    assert "/health" in contract["paths"]


def test_module_reference_lists_every_module():
    modules_md = (DOCS_DIR / "MODULLAR.md").read_text(encoding="utf-8")

    for path in sorted(APP_DIR.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        rel = path.relative_to(BASE_DIR).as_posix()
        assert f"## `{rel}`" in modules_md, f"{rel} ro'yxatda yo'q"


@pytest.mark.parametrize("name", REQUIRED_DOCS[:12])
def test_markdown_links_resolve(name):
    """Hujjat ichidagi nisbiy havolalar mavjud faylga ishora qiladi."""
    text = (DOCS_DIR / name).read_text(encoding="utf-8")
    for target in re.findall(r"\]\(([^)#]+\.(?:md|json))\)", text):
        assert (DOCS_DIR / target).exists(), f"{name}: {target} topilmadi"
