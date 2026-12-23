"""Panelning so‘rov va saqlash modellari."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=6000)]
ModelId = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[a-zA-Z0-9_./:@+-]{1,160}$")]

LEGACY_PROMPT = (
    "Sen Telegram orqali mijozlarga yordam beruvchi AI yordamchisan. "
    "Mijoz tilida muloyim, sodda va qisqa javob ber. Loyiha vazifasi doirasida qol. "
    "Narx, manzil, jadval va xizmatlar uchun faqat berilgan ma’lumotlarga tayan. "
    "Aniq ma’lumot yetishmasa, savol ber yoki administratorga murojaat qilishni tavsiya et. "
    "Buyurtma, to‘lov yoki qabulni tasdiqlama. Tibbiy tashxis va davolash tavsiyasi berma. "
    "Parol, Telegram kodi, karta rekvizitlari va maxfiy ma’lumotlarni so‘rama."
)

DEFAULT_PROMPT = (
    "Telegramda mijozlarga loyiha vazifasi doirasida yordam ber. Mijozning tilida "
    "samimiy va hurmat bilan yoz. O‘zbekcha suhbatda «siz» deb murojaat qil. "
    "Salomga qisqa alik ol, rahmatga iliq javob ber. Oddiy hazil yoki qisqa luqmani "
    "rasmiy rad javobisiz, bir og‘iz gap bilan qarshi ol. Begona mavzuni cho‘zma.\n"
    "Loyiha haqida faqat berilgan faktlarga tayan. Buyurtma, to‘lov yoki qabulni "
    "tasdiqlama. Tibbiy tashxis va davolash tavsiyasi berma. Parol, Telegram kodi, "
    "karta rekvizitlari va maxfiy ma’lumotlarni so‘rama."
)


class Policy(BaseModel):
    """Barcha loyihalar uchun ko‘rsatma va standart model."""

    prompt: Text = DEFAULT_PROMPT
    model: ModelId


class Profile(BaseModel):
    """Loyihaning vazifasi, nomi va ixtiyoriy model tanlovi."""

    name: str = Field(min_length=1, max_length=64)
    role: Text
    model: ModelId | None = None
    model_config = ConfigDict(str_strip_whitespace=True)


class Project(Profile):
    """Panelga qaytariladigan loyiha, sessiya sirlarisiz."""

    id: str
    phone: str
    account: int
    enabled: bool = True
    filename: str = ""
    answers: int = 0


class Phone(BaseModel):
    """Xalqaro formatdagi Telegram raqami."""

    phone: str = Field(pattern=r"^\+[1-9][0-9]{6,14}$")
    project: str | None = None


class Secret(BaseModel):
    """Faqat shu so‘rovda ishlatiladigan kod yoki parol."""

    value: str = Field(min_length=1, max_length=256, repr=False)


class Upload(BaseModel):
    """JSON orqali hajmi cheklangan fayl."""

    name: str = Field(min_length=1, max_length=180)
    data: str


class Save(Profile):
    """Fayl berilmasa eski bazani saqlash yoki olib tashlash mumkin."""

    file: Upload | None = None
    remove: bool = False


class Question(BaseModel):
    """Telegramga yuborilmaydigan sinov savoli."""

    text: str = Field(min_length=1, max_length=1200)
    model_config = ConfigDict(str_strip_whitespace=True)
