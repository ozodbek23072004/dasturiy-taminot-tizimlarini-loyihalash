#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ -d .venv ]; then
  source .venv/bin/activate
fi
case "${1:-}" in
  --check) exec python -m app.main --check ;;
  --legacy) shift; exec python -m app.main "$@" ;;
  *) exec python -m app.api --panel "$@" ;;
esac
