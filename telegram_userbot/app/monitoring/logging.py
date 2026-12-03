"""Tuzilgan (JSON) log formati — mashina o'qishi uchun.

Oddiy matn odam uchun qulay, lekin log yig'uvchi tizim (Loki, ELK) uchun
har bir yozuv bitta JSON qator bo'lishi kerak. Format `LOG_FORMAT=json`
bo'lganda yoqiladi; standart holatda matn formati qoladi.
"""

from __future__ import annotations

import json
import logging


class JsonFormatter(logging.Formatter):
    """Log yozuvini bitta qatorli JSON ga aylantiradi."""

    def format(self, record: logging.LogRecord) -> str:
        """Yozuvni `time`, `level`, `logger`, `message` maydonlari bilan beradi."""
        payload = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["error"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)