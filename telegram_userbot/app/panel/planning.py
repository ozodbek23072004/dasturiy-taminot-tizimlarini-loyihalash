"""Mijozning qayta aloqa haqidagi kelishuvini mahalliy vaqtga bog‘lash."""

import re
from datetime import datetime, time, timedelta

from app.panel.leads import DECLINED

DEFAULT_HOUR = 10
WEEK = 7
MAX_DELAY = timedelta(days=366)
DAYS = ("dushanba", "seshanba", "chorshanba", "payshanba", "juma", "shanba", "yakshanba")
WEEKDAY = re.compile(r"\b(" + "|".join(DAYS) + r")(?:ga|da|dan| kuni)?\b")
WHEN = re.compile(r"\b(?:soat\s*)?([01]?\d|2[0-3]):([0-5]\d)\b|\bsoat\s*([01]?\d|2[0-3])(?:da|ga)?\b")
DELAY = re.compile(r"\b(\d{1,3})\s*(daqiqa|minut|soat|kun|hafta)(?:dan)?\s*(?:keyin|so.ng)\b")
CONTACT = re.compile(r"\b(?:yoz(?:aman|amiz|ing\w*|ib|vor\w*|ish\w*|sangiz)|gaplash\w*|"
                     r"bog['‘’ʻ\x60]?lan\w*|eslat\w*|aloqaga chiq\w*|xabar ber\w*|javob ber\w*)\b")
STOP = re.compile(r"\b(?:yozma\w*|bezovta qilma\w*|eslatma(?:ng\w*)?|bog.lanma\w*|"
                  r"не пишите|не пиши|не беспоко\w*|stop|do not contact|don.t message)\b")
TAG = re.compile(r"\[\s*REJA\b([^\]\n]*)\]?", re.I)
INSTRUCTIONS = """Faqat mijoz suhbatni keyinga qoldirsa yoki qayta yozishni so‘rasa, javobdan keyin
alohida qatorda [REJA YYYY-MM-DD HH:MM] yoz. Bu shu mijozga bir martalik matnli xabar.
Masalan, «dushanba yozaman» ham kelishuv. Vaqt aytilmasa 10:00. Sana noaniq bo‘lsa so‘ra.
Ish vaqti, yetkazib berish, qabul yoki fayl ichidagi sana reja emas. Mijoz rad etsa [REJA BEKOR].
Boshqa hollarda hech qanday belgi qo‘shma. Tizim vaqtini hisobga ol, bajarilgan deb aytma."""


def declines(text: str) -> bool:
    """Mijoz qayta aloqani rad etganini tekshiradi."""
    normalized = " ".join(text.lower().split())
    return bool(STOP.search(normalized) or DECLINED.search(normalized))


def local_date(text: str, now: datetime) -> datetime | None:
    """Aniq hafta kuni yoki nisbiy muddatni AI xizmatidan mustaqil hisoblaydi."""
    text = text.casefold()
    if declines(text) or not CONTACT.search(text):
        return None
    if delay := DELAY.search(text):
        count = int(delay[1])
        units = {"daqiqa": "minutes", "minut": "minutes", "soat": "hours",
                 "kun": "days", "hafta": "weeks"}
        when = now + timedelta(**{units[delay[2]]: count})
        return when if now < when <= now + MAX_DELAY else None
    clock = WHEN.search(text)
    hour = int(clock[1] or clock[3]) if clock else DEFAULT_HOUR
    if "kech" in text and hour < 12:
        hour += 12
    minute = int(clock[2]) if clock and clock[2] else 0
    today = datetime.combine(now.date(), time(hour, minute), now.tzinfo)
    match = WEEKDAY.search(text)
    if match:
        delta = (DAYS.index(match[1]) - now.weekday()) % WEEK
        if "keyingi hafta" in text or "kelasi hafta" in text:
            delta = WEEK - now.weekday() + DAYS.index(match[1])
        return today + timedelta(days=delta or (0 if clock and today > now else WEEK))
    for word, days in (("indinga", 2), ("ertaga", 1), ("bugun", 0)):
        if re.search(rf"\b{word}\w*\b", text):
            when = today + timedelta(days=days)
            return when if when > now else None
    return None


def parse_answer(answer: str, now: datetime) -> tuple[str, datetime | None, bool]:
    """Reja belgisini mijozga ko‘rinadigan javobdan ajratib, muddatni tekshiradi."""
    tags = TAG.findall(answer)
    clean = TAG.sub("", answer).strip()
    if len(tags) != 1:
        return clean, None, False
    value = tags[0].strip()
    try:
        when = datetime.strptime(value, "%Y-%m-%d %H:%M").replace(tzinfo=now.tzinfo)
    except ValueError:
        return clean, None, value.upper() == "BEKOR"
    return clean, when if now < when <= now + MAX_DELAY else None, False


def reminder(text: str) -> str:
    """Kelishilgan suhbatni davom ettirish uchun qisqa matn tanlaydi."""
    if re.search(r"[а-яё]", text.lower()) and not re.search(r"[ўқғҳ]", text.lower()):
        return "Здравствуйте! Мы договаривались вернуться к разговору. Вам сейчас удобно?"
    if re.search(r"\b(?:tomorrow|monday|later|message me|contact me|next week)\b", text.lower()):
        return "Hello! We agreed to follow up. Is now a good time to continue?"
    return "Assalomu alaykum! Kelishganimizdek, yana yozyapman. Suhbatni davom ettirishga hozir qulaymi?"
