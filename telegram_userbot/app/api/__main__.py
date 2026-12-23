"""`python -m app.api` — API serverni ishga tushirish.

    python -m app.api                 # 127.0.0.1:8000
    python -m app.api --port 9000     # boshqa port
"""

from __future__ import annotations

import sys

import uvicorn

from app.config import get_settings


def main() -> None:
    """Serverni ishga tushiradi."""
    settings = get_settings()

    port = settings.api_port
    if "--port" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1])

    if "--panel" in sys.argv:
        print(f"Admin panel → http://{settings.api_host}:{port}")
        uvicorn.run("app.panel.server:app", host=settings.api_host, port=port, access_log=False)
        return

    print("=" * 60)
    print("  Telegram AI Userbot — REST API")
    print("=" * 60)
    print(f"  Manzil  : http://{settings.api_host}:{port}")
    print(f"  Hujjat  : http://{settings.api_host}:{port}/docs")
    print(f"  Sxema   : http://{settings.api_host}:{port}/openapi.json")
    print("=" * 60)

    uvicorn.run(
        "app.api.app:app",
        host=settings.api_host,
        port=port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
