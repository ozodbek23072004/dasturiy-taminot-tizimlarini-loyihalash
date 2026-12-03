"""So'rov jurnali va davomiylik ko'rsatkichi.

Har bir HTTP so'rov boshlanish vaqti bilan o'lchanadi: davomiylik summary
registriga yoziladi, `userbot_http_requests_total` hisoblagichi oshiriladi
va natija jurnalga chiqariladi. Xato bo'lsa — 500 qayd etiladi va xato
to'liq stack bilan jurnalga tushadi.
"""

from __future__ import annotations

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.config import log
from app.monitoring.metrics import Metrics

REQUESTS = "userbot_http_requests_total"
DURATION = "userbot_http_request_duration_seconds"


class RequestLogMiddleware(BaseHTTPMiddleware):
    """So'rovni o'lchaydi, jurnalga yozadi va ko'rsatkichni yangilaydi."""

    def __init__(self, app, metrics: Metrics) -> None:
        super().__init__(app)
        self.metrics = metrics
        self.metrics.describe(REQUESTS, "Jami HTTP so'rovlar")
        self.metrics.describe(DURATION, "HTTP so'rov davomiyligi (sekund)")

    async def dispatch(self, request: Request, call_next):
        """So'rovni bajaradi va natijani qayd etadi."""
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            elapsed = time.perf_counter() - started
            self._record(request, "500", elapsed)
            log.exception("So'rov xato berdi: %s %s", request.method, request.url.path)
            raise

        elapsed = time.perf_counter() - started
        self._record(request, str(response.status_code), elapsed)
        return response

    def _record(self, request: Request, status: str, elapsed: float) -> None:
        """Ko'rsatkich va jurnal yozuvini yangilaydi."""
        self.metrics.inc(REQUESTS, {"method": request.method, "status": status})
        self.metrics.observe(DURATION, elapsed, {"method": request.method})
        log.info(
            "%s %s → %s (%.0f ms)",
            request.method,
            request.url.path,
            status,
            elapsed * 1000,
        )