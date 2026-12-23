"""Ommaviy xabarlar uchun shaxsiy suhbat tarixidan ajratilgan ko‘rsatmalar."""

from datetime import datetime
from typing import TYPE_CHECKING

from app.panel.conversation import LIMITS
from app.panel.models import Project

if TYPE_CHECKING:
    from app.panel.store import Store

POST = """Telegram kanaliga e’lon qilish uchun faqat tayyor post matnini qaytar.
Asosiy yangilikni birinchi satrda ayt. Bitta mavzuni qisqa gaplar va ixcham
abzatslarda yorit. Zarur bo‘lsa oxirida bitta aniq harakatni taklif qil.
Heshteglar kerak bo‘lsa oxiriga qo‘y. Oddiy matn yoz, Markdown ishlatma.
Admin bergan faktlardan foydalan. Sana, narx, havola va va’dalarni o‘ylab topma."""
GROUP = """Telegram guruhida aynan shu xabarga qisqa javob ber. Faqat ommaviy
ma’lumotlarni yoz. Shaxsiy ma’lumotlarni so‘rama va boshqa chatlarni tilga olma."""


def public_messages(store: "Store", project: Project, text: str, now: datetime,
                    *, post: bool) -> list[dict[str, str]]:
    """Guruh javobi yoki kanal posti uchun alohida kontekst tuzadi."""
    facts = store.context(project.id, text) if project.filename else ""
    system = "\n".join((store.policy().prompt, project.role, now.isoformat(), LIMITS,
                        POST if post else GROUP))
    return [{"role": "system", "content": system},
            {"role": "user", "content": f"Loyiha ma’lumotlari:\n{facts}\n\nMatn:\n{text}"}]
