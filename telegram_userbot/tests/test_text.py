"""Matn qoidalari uchun testlar (yadro — tashqi kutubxonasiz)."""

from app.domain.text import split_reply, strip_formatting


def test_strip_formatting_removes_bold():
    assert strip_formatting("**Salom** dunyo") == "Salom dunyo"


def test_strip_formatting_removes_lists_and_headers():
    text = "# Sarlavha\n- birinchi\n- ikkinchi"
    assert strip_formatting(text) == "Sarlavha\nbirinchi\nikkinchi"


def test_short_message_stays_one_part():
    assert split_reply("Xo'p, mayli") == ["Xo'p, mayli"]


def test_empty_message_gives_empty_list():
    assert split_reply("   \n\n  ") == []


def test_long_message_is_split():
    text = (
        "Bugun universitetda darslar ertaroq tugadi. "
        "Keyin kutubxonaga bordim va kitob oldim. "
        "Kechqurun uyga qaytdim va dam oldim. "
        "Ertaga ertalab yana darslar boshlanadi."
    )
    parts = split_reply(text, max_parts=3, soft_limit=80)
    assert 1 < len(parts) <= 3
    assert all(len(part) > 0 for part in parts)
