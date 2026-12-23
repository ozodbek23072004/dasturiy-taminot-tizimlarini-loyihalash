#!/usr/bin/env bash
# Executed over SSH by deploy.sh; stdin is the release tarball.
set -Eeuo pipefail
umask 077
mode=$1
digest=$2
[[ $mode == check || $mode == deploy ]] && [[ $digest =~ ^[a-f0-9]{64}$ ]] || exit 2
cd "$HOME/apps/telegram-userbot"
root=$PWD
unit=telegram-userbot.service
public=https://tgai.ozodbek.codes
local_url=http://127.0.0.1:18765
data="$root/runtime/panel-data"
exec 9>.deploy.lock
flock -n 9 || { echo 'Boshqa deploy davom etyapti.' >&2; exit 1; }
[[ -f code/.env && -x .venv/bin/python && -f $data/projects.db && -f $data/session.key ]]
systemctl --user is-active --quiet "$unit"
stage=$(mktemp -d "$root/.deploy-XXXXXXXX")
backup="$stage/previous"
switching=false
committed=false

restore() {
  echo 'Tekshiruv muvaffaqiyatsiz. Oldingi versiya tiklanmoqda…' >&2
  systemctl --user stop "$unit" || return 1
  if [[ -d $backup/code ]]; then
    if [[ -d code ]]; then mv code "$stage/rejected" || return 1; fi
    mv "$backup/code" code || return 1
  fi
  if [[ -L $backup/venv || -d $backup/venv ]]; then
    mv -Tf "$backup/venv" .venv || return 1
  fi
  if [[ -f $backup/packages ]]; then cp "$backup/packages" requirements-deployed.txt || return 1; fi
  systemctl --user start "$unit" && verify
}

cleanup() {
  local result=$?
  trap - EXIT INT TERM HUP
  if $switching && ! $committed; then
    restore || echo "Tiklashni qo‘lda tekshiring: $backup" >&2
    result=1
  elif ! $switching; then
    rm -rf -- "$stage"
  fi
  exit "$result"
}
trap cleanup EXIT
trap 'exit 1' INT TERM HUP

prepare() {
  cat > "$stage/package.tgz"
  printf '%s  %s\n' "$digest" "$stage/package.tgz" | sha256sum --check --status
  mkdir "$stage/code"
  tar -xzf "$stage/package.tgz" -C "$stage/code" --no-same-owner
  cp code/.env "$stage/code/.env"
  chmod 600 "$stage/code/.env"
  python="$root/.venv/bin/python"
  if ! cmp -s code/requirements.txt "$stage/code/requirements.txt"; then
    python3 -m venv "$stage/venv"
    python="$stage/venv/bin/python"
    "$python" -m pip install --disable-pip-version-check -q -r "$stage/code/requirements.txt"
  fi
  "$python" -m pip check
  "$python" -m pip freeze > "$stage/packages"
}

preflight() (
  cd "$stage/code"
  DATA_DIR="$stage" PYTHONDONTWRITEBYTECODE=1 "$python" - "$data" <<'PY'
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

from app.config import get_settings
from app.panel.server import app
from app.panel.store import Store

source = Path(sys.argv[1])
settings = get_settings()
if not (settings.api_id and settings.api_hash and settings.ai_keys):
    raise SystemExit("Telegram yoki AI sozlamalari to‘liq emas")
with tempfile.TemporaryDirectory(dir="..") as folder:
    path = Path(folder)
    live = sqlite3.connect(f"file:{source}/projects.db?mode=ro", uri=True)
    copy = sqlite3.connect(path / "projects.db")
    live.backup(copy)
    copy.close()
    live.close()
    shutil.copy(source / "session.key", path / "session.key")
    store = Store(path, settings.ai_model)
    if store.db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise SystemExit("Baza yaxlitligi xato")
    if store.db.execute("PRAGMA foreign_key_check").fetchone():
        raise SystemExit("Baza bog‘lanishlari xato")
    for row in store.db.execute("SELECT session FROM projects"):
        store.cipher.decrypt(row[0])
    print("Baza nusxasi va sessiyalar tekshirildi. Loyihalar:", len(store.projects()))
    store.db.close()
PY
)

verify() {
  local asset
  curl -fsS --retry 30 --retry-delay 1 --retry-connrefused --max-time 5 \
    "$local_url/health" -o "$stage/health" 2>"$stage/startup.log" || return 1
  grep -q '"ok"' "$stage/health" || return 1
  systemctl --user is-active --quiet "$unit" || return 1
  curl -fsS --max-time 12 "$public/health" | grep -q '"ok"' || return 1
  for asset in code/app/panel/static/*; do
    [[ -f $asset ]] || continue
    curl -fsS --max-time 12 "$public/static/${asset##*/}" | cmp -s - "$asset" || return 1
  done
}

activate() {
  mkdir "$backup"
  cp requirements-deployed.txt "$backup/packages"
  switching=true
  systemctl --user stop "$unit"
  cp -a "$data" "$backup/panel-data"
  mv code "$backup/code"
  mv "$stage/code" code
  if [[ -d $stage/venv ]]; then
    mv .venv "$backup/venv"
    ln -s "$stage/venv" .venv
  fi
  cp "$stage/packages" requirements-deployed.txt
  systemctl --user start "$unit"
  verify
  committed=true
  echo "Deploy tayyor. Zaxira: $backup"
}

prepare
preflight
if [[ $mode == check ]]; then
  verify
  echo 'Tekshiruv tugadi. Ishlayotgan versiya o‘zgarmadi.'
elif cmp -s code/requirements.txt "$stage/code/requirements.txt" &&
     diff -qr --exclude=__pycache__ code/app "$stage/code/app" >/dev/null; then
  verify
  echo 'Serverdagi kod aynan shu versiya. Qayta ishga tushirish talab qilinmadi.'
else
  activate
fi
echo "$public"
