"""REST API paketi.

`app/api/app.py` — FastAPI ilovasi, `routes.py` — yo'llar,
`schemas.py` — so'rov/javob modellari.
"""

from app.api.app import create_app

__all__ = ["create_app"]
