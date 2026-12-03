"""REST API ilovasi — uchinchi interfeys.

Bot Telegram orqali, konsol demo `demo.cli` orqali ishlaydi; endi shu
yadro ustiga HTTP interfeysi ham qo'shildi. Uchalasi ham bir xil use
case'larni chaqiradi, farqi faqat kirish-chiqishda.

    python -m app.api          # http://127.0.0.1:8000/docs
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.adapters.outbox import OutboxSender
from app.api.routes import router
from app.config import Settings, get_settings
from app.container import Container
from app.domain.events import Event
from app.monitoring.metrics import Metrics, MetricsListener
from app.monitoring.middleware import RequestLogMiddleware


def create_app(settings: Settings | None = None) -> FastAPI:
    """Ilovani yasaydi; testda o'z `Settings` ni berish mumkin."""
    settings = settings or get_settings()

    app = FastAPI(
        title="Telegram AI Userbot — REST API",
        version="1.0.0",
        description=(
            "Userbot yadrosi ustidagi HTTP interfeys. Xabarlar shu yerda "
            "qabul qilinadi, AI javobi tayyorlanadi va chat tarixi qaytariladi."
        ),
        openapi_tags=[
            {"name": "health", "description": "Xizmat holati"},
            {"name": "auth", "description": "Autentifikatsiya va rol"},
            {"name": "chats", "description": "Chatlar va xabarlar"},
            {"name": "monitoring", "description": "Ko'rsatkichlar va monitoring"},
        ],
    )
    app.state.settings = settings
    container = Container(settings=settings, sender=OutboxSender())
    app.state.container = container

    metrics = Metrics()
    app.state.metrics = metrics
    container.events.subscribe(Event, MetricsListener(metrics))

    app.add_middleware(RequestLogMiddleware, metrics=metrics)
    app.include_router(router)

    @app.get("/", include_in_schema=False)
    def root() -> RedirectResponse:
        """Bosh sahifani Swagger hujjatiga yo'naltiradi."""
        return RedirectResponse("/docs")

    return app


app = create_app()
