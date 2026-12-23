"""REST API paketi.

`app/api/app.py` — FastAPI ilovasi, `routes.py` — yo'llar,
`schemas.py` — so'rov/javob modellari.
"""

from fastapi import FastAPI

from app.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Eski REST API faqat bevosita chaqirilganda yuklanadi."""
    from app.api.app import create_app as build

    return build(settings)


__all__ = ["create_app"]
