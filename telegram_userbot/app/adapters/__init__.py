"""Adapterlar — portlarning haqiqiy bajarilishi.

Yadro (domain + usecases) hech qachon telethon yoki openai import qilmaydi.
Barcha "iflos" tafsilotlar shu papkada: API kalitlari, FloodWait, JSON fayl.
"""

from app.adapters.json_state import JsonStateStore
from app.adapters.memory_history import MemoryHistory
from app.adapters.openai_provider import OpenAIProvider
from app.adapters.telethon_sender import TelethonSender

__all__ = [
    "JsonStateStore",
    "MemoryHistory",
    "OpenAIProvider",
    "TelethonSender",
]
