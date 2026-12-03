"""Ko'rsatkichlar registri va Prometheus formati.

Registr uch turdagi o'lchovni saqlaydi:

- **counter** — faqat oshadi (jami so'rovlar, hodisalar);
- **gauge** — hozirgi qiymat (uptime, AI yoqilganmi);
- **summary** — kuzatuvlar to'plami (so'rov davomiyligi): soni, yig'indisi
  va kvantillar.

Barcha amallar `threading.Lock` bilan himoyalangan: FastAPI so'rovlarni
threadpool'da bajaradi, shuning uchun bir vaqtda yozish xavfsiz bo'lishi
kerak. `render()` esa matnni Prometheus o'qiy oladigan ko'rinishda beradi.
"""

from __future__ import annotations

import math
import threading
from collections import defaultdict

Labels = dict[str, str]
Key = tuple[str, tuple[tuple[str, str], ...]]


def _make_key(name: str, labels: Labels | None) -> Key:
    """Metrika nomi va yorliqlarini bitta kalitga yig'adi."""
    return name, tuple(sorted((labels or {}).items()))


def _labels_text(labels: tuple[tuple[str, str], ...]) -> str:
    """Prometheus uchun `{kalit="qiymat"}` satrini yasaydi."""
    if not labels:
        return ""
    items = ",".join(f'{key}="{value}"' for key, value in labels)
    return "{" + items + "}"


def _quantile(values: list[float], q: float) -> float:
    """Tartiblangan ro'yxatdan oddiy kvantilni oladi."""
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(q * len(ordered)) - 1))
    return ordered[index]


class Metrics:
    """Ko'rsatkichlar registri — hisoblagich, gauge va kuzatuvlar."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counters: dict[Key, float] = defaultdict(float)
        self._gauges: dict[Key, float] = {}
        self._observations: dict[Key, list[float]] = defaultdict(list)
        self._help: dict[str, str] = {}

    # ── yozish ───────────────────────────────────────────────────────────────
    def describe(self, name: str, text: str) -> None:
        """Metrika uchun izoh (`# HELP`) yozadi."""
        with self._lock:
            self._help[name] = text

    def inc(self, name: str, labels: Labels | None = None, value: float = 1.0) -> None:
        """Hisoblagichni `value` ga oshiradi."""
        with self._lock:
            self._counters[_make_key(name, labels)] += value

    def gauge(self, name: str, value: float, labels: Labels | None = None) -> None:
        """Gauge qiymatini o'rnatadi."""
        with self._lock:
            self._gauges[_make_key(name, labels)] = float(value)

    def observe(self, name: str, value: float, labels: Labels | None = None) -> None:
        """Kuzatuvni ro'yxatga qo'shadi (davomiylik, hajm va h.k.)."""
        with self._lock:
            self._observations[_make_key(name, labels)].append(float(value))

    # ── o'qish ───────────────────────────────────────────────────────────────
    def counter_value(self, name: str, labels: Labels | None = None) -> float:
        """Bitta hisoblagichning qiymati."""
        with self._lock:
            return self._counters.get(_make_key(name, labels), 0.0)

    def gauge_value(self, name: str, labels: Labels | None = None) -> float:
        """Bitta gauge'ning qiymati (bo'lmasa 0)."""
        with self._lock:
            return self._gauges.get(_make_key(name, labels), 0.0)

    def snapshot(self) -> dict[str, dict]:
        """Barcha ko'rsatkichlarning nusxasi (test va JSON uchun)."""
        with self._lock:
            return {
                "counters": {k[0]: v for k, v in self._counters.items()},
                "gauges": {k[0]: v for k, v in self._gauges.items()},
                "observations": {k[0]: len(v) for k, v in self._observations.items()},
            }

    # ── Prometheus ───────────────────────────────────────────────────────────
    def render(self) -> str:
        """Barcha ko'rsatkichlarni Prometheus matn formatida qaytaradi."""
        with self._lock:
            counters = dict(self._counters)
            gauges = dict(self._gauges)
            observations = {key: list(vals) for key, vals in self._observations.items()}
            help_text = dict(self._help)

        names = sorted(
            {key[0] for key in counters}
            | {key[0] for key in gauges}
            | {key[0] for key in observations}
        )
        lines: list[str] = []

        for name in names:
            note = help_text.get(name, name)

            measured = [key for key in counters if key[0] == name]
            if measured:
                lines += [f"# HELP {name} {note}", f"# TYPE {name} counter"]
                for key in sorted(measured):
                    lines.append(f"{name}{_labels_text(key[1])} {counters[key]:g}")

            measured = [key for key in gauges if key[0] == name]
            if measured:
                lines += [f"# HELP {name} {note}", f"# TYPE {name} gauge"]
                for key in sorted(measured):
                    lines.append(f"{name}{_labels_text(key[1])} {gauges[key]:g}")

            measured = [key for key in observations if key[0] == name]
            if measured:
                lines += [f"# HELP {name} {note}", f"# TYPE {name} summary"]
                for key in sorted(measured):
                    values = observations[key]
                    for q in (0.5, 0.95, 0.99):
                        qlabels = _labels_text(key[1] + (("quantile", f"{q:g}"),))
                        lines.append(f"{name}{qlabels} {_quantile(values, q):g}")
                    lines.append(f"{name}_count{_labels_text(key[1])} {len(values)}")
                    lines.append(f"{name}_sum{_labels_text(key[1])} {sum(values):g}")

        return "\n".join(lines) + ("\n" if lines else "")


class MetricsListener:
    """Hodisalarni `userbot_events_total` hisoblagichiga aylantiradi."""

    def __init__(self, metrics: Metrics) -> None:
        self.metrics = metrics
        metrics.describe("userbot_events_total", "Hodisalar soni (tur bo'yicha)")

    def __call__(self, event) -> None:
        """Hodisa nomi bo'yicha hisoblagichni oshiradi."""
        self.metrics.inc("userbot_events_total", {"event": event.name})