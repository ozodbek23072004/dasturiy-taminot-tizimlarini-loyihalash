#!/usr/bin/env bash
# Loyihani bir buyruq bilan ishga tushirish (loyiha ildizidan):
#
#   ./run.sh          # botni ishga tushiradi
#   ./run.sh --check  # sozlamalarni tekshiradi (tarmoqsiz)
#
# Boshqaruv buyruqlari ekranga chiqariladi (run.sh ichida).
set -euo pipefail
exec "$(dirname "$0")/telegram_userbot/run.sh" "$@"
