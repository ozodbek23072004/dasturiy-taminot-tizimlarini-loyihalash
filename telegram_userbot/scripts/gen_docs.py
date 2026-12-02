"""Hujjatlarni kodning o'zidan yasash.

Qo'lda yozilgan hujjat kod bilan birga eskirib qoladi. Shuning uchun
`docs/API.md`, `docs/MODULLAR.md` va `docs/openapi.json` shu skript bilan
yasaladi: manba — ilovaning OpenAPI sxemasi va `app/` dagi docstring'lar.

    python scripts/gen_docs.py            # docs/ ni yangilaydi
    python scripts/gen_docs.py --check    # farq bormi, faqat tekshiradi

`--check` CI uchun: hujjat koddan orqada qolsa, noldan boshqa kod qaytaradi.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
APP_DIR = BASE_DIR / "app"
DOCS_DIR = BASE_DIR / "docs"

HEADER = (
    "<!-- Bu fayl qo'lda yozilmagan: python scripts/gen_docs.py -->\n\n"
)


# ── OpenAPI ──────────────────────────────────────────────────────────────────
def openapi_schema() -> dict:
    """Ilovaning OpenAPI sxemasini tarmoqsiz oladi."""
    sys.path.insert(0, str(BASE_DIR))
    from app.api.app import create_app
    from app.config import Settings

    return create_app(Settings(ai_provider="demo")).openapi()


def render_openapi_json(schema: dict) -> str:
    return json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _schema_name(ref: dict | None) -> str:
    """`$ref` dan model nomini ajratadi."""
    if not ref:
        return "—"
    return ref.get("$ref", "").rsplit("/", 1)[-1] or "—"


def render_api_md(schema: dict) -> str:
    """OpenAPI sxemasidan yo'llar jadvali va tavsifini yasaydi."""
    info = schema["info"]
    lines = [
        HEADER.rstrip(),
        "",
        "# REST API — ma'lumotnoma",
        "",
        f"**{info['title']}** · versiya {info['version']}",
        "",
        info.get("description", "").strip(),
        "",
        "Mashina o'qiydigan shartnoma: [`openapi.json`](openapi.json).",
        "",
        "## Yo'llar",
        "",
        "| Metod | Yo'l | Tavsif | Muvaffaqiyatli javob |",
        "|---|---|---|---|",
    ]

    for path, methods in schema["paths"].items():
        for method, spec in methods.items():
            ok = next(
                (code for code in spec["responses"] if code.startswith("2")), "—"
            )
            lines.append(
                f"| `{method.upper()}` | `{path}` | {spec.get('summary', '—')} | {ok} |"
            )

    lines += ["", "## Batafsil", ""]
    for path, methods in schema["paths"].items():
        for method, spec in methods.items():
            lines += [f"### `{method.upper()} {path}`", ""]
            if spec.get("summary"):
                lines += [f"**{spec['summary']}**", ""]
            if spec.get("description"):
                lines += [spec["description"].strip(), ""]

            params = spec.get("parameters") or []
            if params:
                lines += ["| Parametr | Joy | Turi | Majburiy |", "|---|---|---|---|"]
                for param in params:
                    kind = param.get("schema", {}).get("type", "—")
                    required = "ha" if param.get("required") else "yo'q"
                    lines.append(
                        f"| `{param['name']}` | {param.get('in', '—')} | "
                        f"{kind} | {required} |"
                    )
                lines.append("")

            body = spec.get("requestBody")
            if body:
                model = _schema_name(
                    body["content"]["application/json"].get("schema")
                )
                lines += [f"**So'rov tanasi:** `{model}`", ""]

            lines += ["| Kod | Ma'nosi |", "|---|---|"]
            for code, response in spec["responses"].items():
                desc = response.get("description", "—")
                model = _schema_name(
                    (response.get("content") or {})
                    .get("application/json", {})
                    .get("schema")
                )
                if model != "—":
                    desc = f"{desc} → `{model}`"
                lines.append(f"| {code} | {desc} |")
            lines.append("")

    schemas = schema.get("components", {}).get("schemas", {})
    lines += ["## Modellar", ""]
    for name in sorted(schemas):
        model = schemas[name]
        if "Validation" in name:            # FastAPI ning ichki modellari
            continue
        lines += [f"### `{name}`", ""]
        if model.get("description"):
            lines += [model["description"].strip(), ""]
        lines += ["| Maydon | Turi | Majburiy | Tavsif |", "|---|---|---|---|"]
        for field, spec in model.get("properties", {}).items():
            kind = spec.get("type") or spec.get("anyOf", [{}])[0].get("type", "—")
            required = "ha" if field in model.get("required", []) else "yo'q"
            lines.append(
                f"| `{field}` | {kind} | {required} | {spec.get('description', '—')} |"
            )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


# ── Modullar ─────────────────────────────────────────────────────────────────
def _first_line(text: str | None) -> str:
    if not text:
        return "—"
    return " ".join(text.strip().splitlines()[0].split())


def _signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    args = [a.arg for a in node.args.args if a.arg not in {"self", "cls"}]
    prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    return f"{prefix} {node.name}({', '.join(args)})"


def render_modules_md() -> str:
    """`app/` dagi modul, sinf va funksiyalarni docstring bilan chiqaradi."""
    lines = [
        HEADER.rstrip(),
        "",
        "# Modullar va interfeyslar",
        "",
        "Har bir modulning vazifasi va ommaviy interfeyslari. Tavsiflar "
        "to'g'ridan-to'g'ri koddagi docstring'lardan olinadi, shuning uchun "
        "hujjat bilan kod bir xil manbadan chiqadi.",
        "",
    ]

    for path in sorted(APP_DIR.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        rel = path.relative_to(BASE_DIR).as_posix()

        lines += [f"## `{rel}`", ""]
        lines += [_first_line(ast.get_docstring(tree)), ""]

        classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
        funcs = [
            n
            for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]

        if classes:
            lines += ["| Sinf | Vazifasi |", "|---|---|"]
            for cls in classes:
                lines.append(f"| `{cls.name}` | {_first_line(ast.get_docstring(cls))} |")
            lines.append("")

            for cls in classes:
                methods = [
                    m
                    for m in cls.body
                    if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and not m.name.startswith("_")
                ]
                if not methods:
                    continue
                lines += [f"**`{cls.name}` metodlari**", ""]
                lines += ["| Metod | Vazifasi |", "|---|---|"]
                for m in methods:
                    lines.append(
                        f"| `{m.name}()` | {_first_line(ast.get_docstring(m))} |"
                    )
                lines.append("")

        if funcs:
            lines += ["| Funksiya | Vazifasi |", "|---|---|"]
            for f in funcs:
                if f.name.startswith("_"):
                    continue
                lines.append(f"| `{_signature(f)}` | {_first_line(ast.get_docstring(f))} |")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


# ── Yozish va tekshirish ─────────────────────────────────────────────────────
def build() -> dict[str, str]:
    """Yasaladigan barcha hujjatlar: fayl nomi → matn."""
    schema = openapi_schema()
    return {
        "openapi.json": render_openapi_json(schema),
        "API.md": render_api_md(schema),
        "MODULLAR.md": render_modules_md(),
    }


def write_docs() -> list[str]:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    written = []
    for name, content in build().items():
        (DOCS_DIR / name).write_text(content, encoding="utf-8")
        written.append(name)
    return written


def check_docs() -> list[str]:
    """Koddan farq qiladigan hujjatlarni qaytaradi."""
    stale = []
    for name, content in build().items():
        path = DOCS_DIR / name
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            stale.append(name)
    return stale


def main() -> int:
    parser = argparse.ArgumentParser(description="Hujjatlarni koddan yasash")
    parser.add_argument(
        "--check", action="store_true", help="faqat tekshiradi, yozmaydi"
    )
    args = parser.parse_args()

    if args.check:
        stale = check_docs()
        if stale:
            print("Hujjat koddan orqada:", ", ".join(stale))
            print("Yangilash: python scripts/gen_docs.py")
            return 1
        print("Hujjatlar kod bilan mos.")
        return 0

    for name in write_docs():
        size = (DOCS_DIR / name).stat().st_size
        print(f"  docs/{name:<14} {size:>6} bayt")
    print("Tayyor.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
