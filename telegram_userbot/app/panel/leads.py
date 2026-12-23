"""Lidni mahalliy qoidalar bilan aniqlash va loyihalar bo‘yicha saqlash."""

import re
import sqlite3
from dataclasses import dataclass
from enum import StrEnum

from app.domain.messages import ChatMessage

PAGE_SIZE = 20
PHONE_ONLY = "Telefon qoldirdi"
SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
    project TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    uid INTEGER NOT NULL, name TEXT NOT NULL, username TEXT NOT NULL,
    phone TEXT NOT NULL, reason TEXT NOT NULL, created INTEGER NOT NULL,
    updated INTEGER NOT NULL, hot_since INTEGER, status TEXT NOT NULL DEFAULT 'new',
    PRIMARY KEY(project, uid)
);
CREATE INDEX IF NOT EXISTS leads_recent ON leads(project, updated DESC, uid);
CREATE INDEX IF NOT EXISTS leads_status ON leads(project, status, updated DESC, uid);
CREATE INDEX IF NOT EXISTS leads_created ON leads(project, created);
CREATE INDEX IF NOT EXISTS leads_hot ON leads(project, hot_since);
CREATE TABLE IF NOT EXISTS activity (
    project TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    day TEXT NOT NULL, incoming INTEGER NOT NULL DEFAULT 0, replies INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(project, day)
);
"""

# Kartalar va narxlarni raqam deb olmaslik uchun mahalliy prefikslar tekshiriladi.
PHONE = re.compile(
    r"(?<![\w+])(?:(?P<country>\+?998)[ ()-]*)?(?P<local>(?:33|50|55|77|88|9[01345789])"
    r"(?:[ ()-]*[0-9]){7})(?!\w)"
)
DECLINED = re.compile(
    r"\b(?:kerak emas|olmayman|qiziqmayman|qiziqtirmay\w*|bekor qil\w*|керак эмас|олмайман|қизиқтирмай\w*|"
    r"не (?:нуж\w*|надо|интересует|хочу)|отмен\w*|no thanks|not interested)\b"
)
INTENTS = (
    ("Buyurtma", True, r"buyurtma\w*|sotib ol\w*|olmoqchi\w*|xarid qil\w*|"
     r"буюртма\w*|сотиб ол\w*|олмоқчи\w*|заказ\w*|купить|place an order|want to buy"),
    ("Qabul yoki bron", True, r"yozilmoqchi\w*|yozib qo[‘’'ʻ`]?y\w*|qabulga|bron\w*|band qil\w*|"
     r"қабулга|ёзилмоқчи\w*|записаться|запишите|забронировать|book an? \w+"),
    ("Qayta aloqa", True, r"qo['‘’ʻ`]?ng['‘’ʻ`]?iroq qil\w*|telefon qil\w*|bog['‘’ʻ`]?laning\w*|"
     r"қўнғироқ қил\w*|перезвоните|позвоните|call me"),
    ("Narx", False, r"narx\w*|narh\w*|necha pul|nechpul|qancha(?: turadi)?|chegirma\w*|"
     r"нарх\w*|қанча|неча пул|цена|цену|стоимость\w*|сколько стоит|price|how much"),
    ("Mavjudlik yoki yetkazish", False, r"bormi|mavjudmi|olsa bo[‘’'ʻ`]?ladimi|yetkazib ber\w*|yetkazish\w*|dostavka\w*|"
     r"борми|етказиб бер\w*|доставк\w*|в наличии|available|delivery"),
    ("Qiziqish", False, r"qiziqyapman|qiziqmoqdaman|qiziqdim|qiziqaman|qiziqib|qiziqtir\w*|kursga|"
     r"қизиқ\w*|интересует|интересуюсь|interested in"),
)
RULES = [(label, hot, re.compile(rf"\b(?:{pattern})\b")) for label, hot, pattern in INTENTS]


class Status(StrEnum):
    """Administrator belgilaydigan savdo bosqichi."""
    NEW = "new"
    CONTACTED = "contacted"
    WON = "won"
    LOST = "lost"


LABELS = {Status.NEW: "Yangi", Status.CONTACTED: "Bog‘lanildi",
          Status.WON: "Sotildi", Status.LOST: "Rad etildi"}


@dataclass(frozen=True)
class Interest:
    """Aniqlangan qiziqish sababi, darajasi va ixtiyoriy raqam."""
    reason: str
    hot: bool
    phone: str


def _phone(text: str) -> str:
    for match in PHONE.finditer(text):
        if re.search(r"\d[ -]*$", text[:match.start()]) or re.match(r"[ -]*\d", text[match.end():]):
            continue
        digits = re.sub(r"\D", "", match["local"])
        if match["country"] or text == match[0] or re.search(
            r"\b(?:tel\w*|raqam\w*|номер\w*|phone)\b", text
        ):
            return "+998" + digits
    return ""


def classify(text: str) -> Interest | None:
    """Mijoz matnidan qiziqish belgisini qidiradi."""
    normalized = " ".join(text.casefold().split())
    if DECLINED.search(normalized):
        return None
    phone = _phone(normalized)
    for label, hot, rule in RULES:
        if rule.search(normalized):
            return Interest(label, hot or bool(phone), phone)
    return Interest(PHONE_ONLY, True, phone) if phone else None


class LeadBook:
    """Har loyiha va Telegram ID uchun bitta lid yuritadi."""
    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db
        self.db.executescript(SCHEMA)
        self.dirty = {row[0] for row in db.execute("SELECT DISTINCT project FROM leads")}

    def record(self, key: str, message: ChatMessage, name: str, username: str,
               timestamp: int, day: str, *, deferred: bool = False) -> None:
        """Kiruvchi xabarni sanaydi va qiziqish aniqlansa lidni yangilaydi."""
        interest = classify(message.text)
        if deferred and not interest:
            interest = Interest("Qayta aloqa", False, "")
        with self.db:
            self.db.execute("""
                INSERT INTO activity(project,day,incoming) VALUES(?,?,1)
                ON CONFLICT(project,day) DO UPDATE SET incoming=incoming+1
            """, (key, day))
            if not interest:
                return
            self.db.execute("""
                INSERT INTO leads(project,uid,name,username,phone,reason,created,updated,hot_since)
                VALUES(?,?,?,?,?,?,?,?,?)
                ON CONFLICT(project,uid) DO UPDATE SET
                    name=excluded.name,username=excluded.username,updated=excluded.updated,
                    phone=coalesce(nullif(excluded.phone,''),leads.phone),
                    reason=CASE WHEN excluded.reason=? THEN leads.reason
                                WHEN leads.hot_since IS NULL OR excluded.hot_since IS NOT NULL
                                THEN excluded.reason ELSE leads.reason END,
                    hot_since=coalesce(leads.hot_since,excluded.hot_since)
            """, (key, message.sender_id, name, username, interest.phone, interest.reason,
                  timestamp, timestamp, timestamp if interest.hot else None, PHONE_ONLY))
        self.dirty.add(key)

    def change(self, key: str, uid: int, status: Status) -> None:
        """Lidning savdo bosqichini saqlaydi."""
        with self.db:
            result = self.db.execute("UPDATE leads SET status=? WHERE project=? AND uid=?",
                                     (status, key, uid))
            if not result.rowcount:
                raise KeyError(uid)
        self.dirty.add(key)

    def counts(self, key: str) -> dict[str, int]:
        """Har bir bosqichdagi lidlar sonini oladi."""
        return dict(self.db.execute("SELECT status,count(*) FROM leads WHERE project=? GROUP BY status",
                                    (key,)))

    def page(self, key: str, status: Status | None, offset: int) -> dict:
        """Lidlarni oxirgi murojaat vaqti bo‘yicha qaytaradi."""
        counts = self.counts(key)
        clause = " AND status=?" if status else ""
        args = (key, status) if status else (key,)
        rows = self.db.execute(f"""
            SELECT uid,name,username,phone,reason,created,updated,hot_since,status
            FROM leads WHERE project=?{clause} ORDER BY updated DESC,uid LIMIT ? OFFSET ?
        """, (*args, PAGE_SIZE, offset))
        return {"items": [dict(row) for row in rows], "counts": counts, "labels": LABELS,
                "limit": PAGE_SIZE}
