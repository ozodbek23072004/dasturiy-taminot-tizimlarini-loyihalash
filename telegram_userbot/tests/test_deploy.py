"""Exercise deployment and rollback in a disposable home, without SSH or Telegram."""

import hashlib
import io
import os
import shutil
import sqlite3
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

ROOT = Path(__file__).resolve().parents[1]


def _command(path: Path, body: str) -> None:
    path.write_text("#!/bin/bash\nset -eu\n" + body)
    path.chmod(0o700)


def _server(home: Path) -> Path:
    server = home / "apps/telegram-userbot"
    data = server / "runtime/panel-data"
    data.mkdir(parents=True)
    sqlite3.connect(data / "projects.db").close()
    (data / "session.key").write_bytes(Fernet.generate_key())
    (server / "code/app/panel/static").mkdir(parents=True)
    (server / "code/app/panel/static/panel.js").write_text("previous")
    (server / "code/.env").write_text("API_ID=1\nAPI_HASH=test\nAI_API_KEY=test\n")
    shutil.copy(ROOT / "requirements.txt", server / "code")
    (server / "requirements-deployed.txt").touch()
    (server / ".venv/bin").mkdir(parents=True)
    _command(server / ".venv/bin/python", 'if [[ $1 != -m ]]; then exec "$PYTHON" "$@"; fi\n')
    _command(home / "systemctl", 'echo "$2" >> "$HOME/events"\n')
    _command(home / "curl", '''
if [[ "$*" == *127.0.0.1* ]]; then
    if [[ $FAIL == yes && -f code/app/panel/server.py ]]; then exit 22; fi
    while [[ "$1" != -o ]]; do shift; done
    echo '{"status":"ok"}' > "$2"
elif [[ "$*" == */health ]]; then
    echo '{"status":"ok"}'
else
    asset=${!#}
    cat "code/app/panel/static/${asset##*/}"
fi
''')
    return server


@pytest.mark.parametrize("fail", ["yes", "no"])
def test_release_switch_and_rollback(tmp_path, fail):
    server = _server(tmp_path)
    package = io.BytesIO()
    with tarfile.open(fileobj=package, mode="w:gz") as archive:
        archive.add(ROOT / "requirements.txt", "requirements.txt")
        for file in (ROOT / "app").rglob("*"):
            if file.is_file() and file.suffix in {".py", ".js", ".css", ".svg", ".html"}:
                archive.add(file, str(file.relative_to(ROOT)))
    payload = package.getvalue()
    env = dict(HOME=str(tmp_path), PATH=f"{tmp_path}:{os.environ['PATH']}", PYTHON=sys.executable, FAIL=fail)
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/deploy_remote.sh"), "deploy", hashlib.sha256(payload).hexdigest()],
        env=env, input=payload, capture_output=True, timeout=30,
    )
    assert (result.returncode == 0) == (fail == "no"), result.stderr
    assert (server / "code/.env").read_text().startswith("API_ID=1")
    assert (server / "code/app/panel/server.py").exists() == (fail == "no")
    assert next(server.glob(".deploy-*/previous/panel-data/session.key")).exists()
    events = (tmp_path / "events").read_text().splitlines()
    assert events.count("start") == (2 if fail == "yes" else 1)
    assert events[-1] == "is-active"
