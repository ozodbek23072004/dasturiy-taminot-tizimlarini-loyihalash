"""CI konfiguratsiyasi uchun testlar.

Workflow oddiy YAML sifatida o'qiladi va muhim qadamlar joyida ekani
tekshiriladi — shunda CI fayli tasodifan buzilib qolmaydi.
"""

from __future__ import annotations

import pytest
import yaml

from app.config import BASE_DIR
from scripts.ci import STEPS

WORKFLOW = BASE_DIR.parent / ".github" / "workflows" / "ci.yml"
JOB = "tekshiruv"


@pytest.fixture(scope="module")
def workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def triggers(workflow: dict) -> dict:
    """`on:` kaliti YAML'da ba'zan True bo'lib o'qiladi."""
    return workflow.get("on") or workflow.get(True) or {}


def commands(workflow: dict) -> str:
    """Workflow'dagi barcha `run:` qatorlari."""
    steps = workflow["jobs"][JOB]["steps"]
    return "\n".join(step.get("run", "") for step in steps)


def test_workflow_file_exists():
    assert WORKFLOW.exists()


def test_workflow_runs_on_push_and_pull_request(workflow):
    found = triggers(workflow)

    assert "push" in found
    assert "pull_request" in found


def test_deploy_only_after_main_push_checks(workflow):
    deploy = workflow["jobs"]["deploy"]
    assert deploy["needs"] == JOB
    assert deploy["if"] == "github.event_name == 'push' && github.ref == 'refs/heads/main'"
    assert deploy["environment"]["name"] == "serfayz"
    assert "GITHUB_SHA" in deploy["steps"][0]["run"]
    assert "StrictHostKeyChecking=yes" in deploy["steps"][0]["run"]


def test_workflow_uses_python_312(workflow):
    matrix = workflow["jobs"][JOB]["strategy"]["matrix"]

    assert "3.12" in matrix["python-version"]


def test_workflow_installs_from_dev_requirements(workflow):
    assert "requirements-dev.txt" in commands(workflow)


def test_workflow_runs_tests_docs_and_docker(workflow):
    text = commands(workflow)

    assert "scripts/test_report.py --check" in text
    assert "scripts/gen_docs.py --check" in text
    assert "scripts/check_docker.py" in text


def test_local_ci_covers_the_same_checks():
    text = " ".join(" ".join(command) for _, command in STEPS)

    assert "test_report.py" in text
    assert "gen_docs.py" in text
    assert "check_docker.py" in text


def test_local_ci_compiles_before_testing():
    names = [name for name, _ in STEPS]

    assert names[0] == "Kompilyatsiya"
    assert "Sinovlar" in names