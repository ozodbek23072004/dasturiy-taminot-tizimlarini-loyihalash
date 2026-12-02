"""Tarmoqsiz AI — demo, test va kalitsiz sinov uchun.

`AIProvider` portining eng sodda bajarilishi. Kalit ham, internet ham
kerak emas, lekin qolgan kod yo'li (use case'lar, limit, xotira) haqiqiy
bo'lib qoladi.
"""

from __future__ import annotations

DEFAULT_ANSWERS: tuple[tuple[str, str], ...] = (
    ("salom", "Salom! Ishlar joyida, o'zing-chi?"),
    ("dars", "Darslar yaxshi o'tdi, keyin kutubxonaga bordim."),
    ("reja", "Hozircha aniq reja yo'q, kechqurun o'ylayman."),
)


class DemoAI:
    """Kalit so'z bo'yicha tayyor javob qaytaradi."""

    def __init__(self, answers: tuple[tuple[str, str], ...] = DEFAULT_ANSWERS) -> None:
        self.answers = answers

    async def complete(self, messages: list[dict]) -> str:
        """Kalit so'z bo'yicha tayyor javob qaytaradi."""
        question = (messages[-1]["content"] or "").lower()
        for keyword, answer in self.answers:
            if keyword in question:
                return answer
        return "Tushunarli. Hozir band edim, keyinroq batafsil yozaman."
