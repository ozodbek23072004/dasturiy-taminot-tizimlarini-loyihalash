#!/usr/bin/env bash
# Deploy this working tree to the existing Muloqot service, without a Git push.
set -Eeuo pipefail
umask 077
cd "$(dirname "${BASH_SOURCE[0]}")"

target=serfayz
mode=deploy
case "${1:-}" in
  --check) mode=check ;;
  --help|-h) echo 'Usage: ./deploy.sh [--check]'; exit 0 ;;
  '') ;;
  *) echo 'Usage: ./deploy.sh [--check]' >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || exit 2
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
ssh_options=(-o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=12 -o ServerAliveInterval=20)
archive="$work/code.tar.gz"

echo 'Mahalliy testlar va JavaScript tekshirilmoqda…'
.venv/bin/python -m pytest -q
for file in app/panel/static/*.js; do node --check "$file"; done

# Include new, uncommitted modules but never send credentials or session data.
{
  printf 'requirements.txt\0'
  find app -type f \( -name '*.py' -o -name '*.html' -o -name '*.js' -o -name '*.css' -o -name '*.svg' \) -print0
} | sort -z | tar --null -T - -czf "$archive"
digest=$(sha256sum "$archive" | cut -d' ' -f1)
echo "VPS tekshirilmoqda · $target"
# The remote script receives the archive on stdin. Only its own source is encoded.
installer=$(base64 -w0 scripts/deploy_remote.sh)
ssh "${ssh_options[@]}" "$target" \
  "bash -c \"\$(printf '%s' '$installer' | base64 -d)\" deploy '$mode' '$digest'" < "$archive"
