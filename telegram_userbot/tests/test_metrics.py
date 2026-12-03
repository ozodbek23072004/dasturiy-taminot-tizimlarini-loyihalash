"""Ko'rsatkichlar va monitoring uchun testlar.

Registrning uch o'lchovi (counter, gauge, summary), Prometheus matni,
so'rov jurnali, hodisa hisoblagichi va JSON log formati tekshiriladi.
"""

from __future__ import annotations

import json
import logging

from fastapi.testclient import TestClient

from app.api.app import create_app
from app.config import Settings
from app.domain.events import ReplyDelivered
from app.monitoring.logging import JsonFormatter
from app.monitoring.metrics import Metrics, MetricsListener


def make_client() -> TestClient:
    """Demo sozlamalari bilan ilovani yasaydi."""
    return TestClient(
        create_app(
            Settings(
                ai_provider="demo",
                history_backend="memory",
                max_rpm=100,
                max_rph=1000,
                deliver_gap_min=0.0,
                deliver_gap_max=0.0,
                reply_to_chance=0.0,
            )
        )
    )


# ── registr ──────────────────────────────────────────────────────────────────
def test_counter_increases():
    metrics = Metrics()
    metrics.inc("x")
    metrics.inc("x", {"a": "b"})
    metrics.inc("x", {"a": "b"}, 2)

    assert metrics.counter_value("x") == 1
    assert metrics.counter_value("x", {"a": "b"}) == 3


def test_gauge_keeps_last_value():
    metrics = Metrics()
    metrics.gauge("up", 1)
    metrics.gauge("up", 7)

    assert metrics.gauge_value("up") == 7


def test_observe_renders_summary():
    metrics = Metrics()
    metrics.describe("latency", "kechikish")
    for value in (0.1, 0.2, 0.3):
        metrics.observe("latency", value)

    text = metrics.render()

    assert "# TYPE latency summary" in text
    assert "latency_count 3" in text
    assert "latency_sum 0.6" in text
    assert 'quantile="0.5"' in text


def test_render_includes_labels():
    metrics = Metrics()
    metrics.inc("requests", {"method": "GET", "status": "200"})

    assert 'requests{method="GET",status="200"} 1' in metrics.render()


def test_snapshot_counts_each_kind():
    metrics = Metrics()
    metrics.inc("a")
    metrics.gauge("b", 1)
    metrics.observe("c", 0.5)

    snapshot = metrics.snapshot()

    assert snapshot["counters"]["a"] == 1
    assert snapshot["gauges"]["b"] == 1
    assert snapshot["observations"]["c"] == 1


def test_listener_counts_events():
    metrics = Metrics()
    listener = MetricsListener(metrics)
    listener(ReplyDelivered(chat_id=1, parts=1, chars=3))
    listener(ReplyDelivered(chat_id=2, parts=1, chars=4))

    assert metrics.counter_value(
        "userbot_events_total", {"event": "ReplyDelivered"}
    ) == 2


# ── /metrics yo'li ───────────────────────────────────────────────────────────
def test_metrics_endpoint_renders_prometheus():
    client = make_client()
    client.get("/health")

    response = client.get("/metrics")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "userbot_http_requests_total" in response.text
    assert "userbot_uptime_seconds" in response.text


def test_request_counter_tracks_status_codes():
    client = make_client()
    client.get("/nope")                    # 404

    body = client.get("/metrics").text

    assert 'userbot_http_requests_total{method="GET",status="404"}' in body


def test_events_appear_after_message():
    client = make_client()
    client.post("/chats/11/messages", json={"text": "Salom, nima gap?"})

    body = client.get("/metrics").text

    assert 'userbot_events_total{event="ReplyDelivered"}' in body


# ── JSON jurnal ──────────────────────────────────────────────────────────────
def test_json_formatter_is_valid_json():
    record = logging.LogRecord(
        "test", logging.INFO, __file__, 1, "salom %s", ("dunyo",), None
    )

    payload = json.loads(JsonFormatter().format(record))

    assert payload["message"] == "salom dunyo"
    assert payload["level"] == "INFO"