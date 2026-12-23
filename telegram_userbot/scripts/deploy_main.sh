#!/usr/bin/env bash
# Forced SSH command installed on serfayz. Accept only the tested main commit.
set -Eeuo pipefail
umask 077
sha=${SSH_ORIGINAL_COMMAND:-}
[[ $sha =~ ^[0-9a-f]{40}$ ]] || exit 2
cd "$HOME/apps/telegram-userbot"
repo=https://github.com/ozodbek23072004/dasturiy-taminot-tizimlarini-loyihalash.git
export GIT_TERMINAL_PROMPT=0
exec 8>.github-deploy.lock
flock -w 120 8
work=$(mktemp -d "$PWD/.github-XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mirror="$PWD/.main.git"
if [[ ! -d $mirror ]]; then git init -q --bare "$mirror"; fi
git --git-dir="$mirror" fetch -q --depth=1 --no-tags "$repo" refs/heads/main
head=$(git --git-dir="$mirror" rev-parse FETCH_HEAD)
if [[ $head != "$sha" ]]; then
  echo 'main yangilangan. Eski commit o‘rnatilmaydi.' >&2
  exit 1
fi

tree="$sha:telegram_userbot"
git --git-dir="$mirror" archive --format=tar.gz "$tree" app requirements.txt > "$work/code.tgz"
git --git-dir="$mirror" show "$tree/scripts/deploy_remote.sh" > "$work/install.sh"
digest=$(sha256sum "$work/code.tgz" | cut -d' ' -f1)
bash "$work/install.sh" deploy "$digest" < "$work/code.tgz"
printf '%s\n' "$sha" > "$work/commit"
mv "$work/commit" .deployed-commit
echo "Tekshirildi va o‘rnatildi: $sha"
