"""Konteyner konfiguratsiyasi uchun testlar.

Testlar Docker daemon'ini talab qilmaydi: Dockerfile matn sifatida
o'qiladi, compose esa `docker compose config` bilan (klientda) tekshiriladi.
Docker umuman bo'lmasa, compose testlari o'tkazib yuboriladi.
"""

import os
import subprocess
import sys

import pytest

from app.config import BASE_DIR, DATA_DIR
from scripts.check_docker import (
    BASE,
    COMPOSE,
    DOCKERFILE,
    DOCKERIGNORE,
    check,
    compose_config,
    instruction,
    stages,
)


@pytest.fixture(scope="module")
def compose() -> dict:
    config = compose_config()
    if config is None:
        pytest.skip("docker compose topilmadi")
    return config


@pytest.fixture(scope="module")
def dockerfile() -> str:
    return DOCKERFILE.read_text(encoding="utf-8")


# ── Dockerfile ───────────────────────────────────────────────────────────────
def test_dockerfile_is_multistage(dockerfile):
    found = stages(dockerfile)

    assert [alias for _, alias in found] == ["builder", "runtime"]
    assert found[0][0] == found[1][0]          # bitta bazaviy obraz


def test_runtime_is_not_root(dockerfile):
    assert instruction(dockerfile, "USER") == "bot"


def test_healthcheck_hits_health_endpoint(dockerfile):
    assert "HEALTHCHECK" in dockerfile
    assert "/health" in dockerfile


def test_default_command_serves_api(dockerfile):
    assert "app.api" in instruction(dockerfile, "CMD")


def test_runtime_uses_venv_from_builder(dockerfile):
    assert "COPY --from=builder /opt/venv /opt/venv" in dockerfile


def test_api_binds_all_interfaces(dockerfile):
    """Konteyner ichida API 0.0.0.0 ga bog'lanadi, aks holda port chiqmaydi."""
    assert "API_HOST=0.0.0.0" in dockerfile


# ── .dockerignore ────────────────────────────────────────────────────────────
def test_dockerignore_keeps_secrets_out():
    lines = {
        line.strip()
        for line in DOCKERIGNORE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }

    for pattern in (".env", "*.session", "*.session-journal", "userbot.db", ".venv", ".git"):
        assert pattern in lines, f"{pattern} .dockerignore ichida yo'q"


def test_build_context_excludes_tests_and_docs():
    text = DOCKERIGNORE.read_text(encoding="utf-8")

    assert "tests/" in text
    assert "docs/" in text


# ── compose ──────────────────────────────────────────────────────────────────
def test_compose_has_two_services(compose):
    assert set(compose["services"]) == {"api", "bot"}


def test_compose_uses_the_built_image(compose):
    for name in ("api", "bot"):
        assert compose["services"][name]["image"] == "telegram-userbot:1.0"


def test_api_publishes_port_8765(compose):
    ports = compose["services"]["api"]["ports"]

    assert any(str(port["published"]) == "8765" for port in ports)
    assert any(str(port["target"]) == "8000" for port in ports)


def test_data_volume_is_mounted(compose):
    for name in ("api", "bot"):
        volumes = compose["services"][name]["volumes"]

        assert any(volume["target"] == "/data" for volume in volumes)
        assert compose["services"][name]["environment"]["DATA_DIR"] == "/data"


def test_bot_service_is_profiled(compose):
    assert compose["services"]["bot"]["profiles"] == ["bot"]


def test_bot_healthcheck_is_disabled(compose):
    assert compose["services"]["bot"]["healthcheck"]["disable"] is True


def test_check_reports_no_problems():
    assert check() == []


# ── sozlamalar ───────────────────────────────────────────────────────────────
def test_data_dir_defaults_to_project():
    assert DATA_DIR == BASE_DIR


def test_paths_follow_data_dir(tmp_path):
    """DATA_DIR berilsa, baza va log o'sha jildga ko'chadi."""
    env = {**os.environ, "DATA_DIR": str(tmp_path)}
    result = subprocess.run(
        [sys.executable, "-c", "from app.config import DB_FILE; print(DB_FILE)"],
        cwd=BASE,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == str(tmp_path / "userbot.db")


def test_compose_file_exists():
    assert COMPOSE.exists()