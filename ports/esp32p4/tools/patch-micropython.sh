#!/usr/bin/env bash
# Aplica ports/esp32p4/patches/micropython-*.patch no MicroPython de deps/.
# Idempotente. Chamado pelo setup.sh e pelo build.sh; precisa do env.sh ou de
# MICROPYTHON_DIR.
set -euo pipefail
PATCHES="$(cd "$(dirname -- "$0")/../patches" && pwd)"
for p in "$PATCHES"/micropython-*.patch; do
  if git -C "$MICROPYTHON_DIR" apply --reverse --check "$p" 2> /dev/null; then
    continue
  fi
  git -C "$MICROPYTHON_DIR" apply "$p" || {
    echo "could not apply $(basename "$p") to $MICROPYTHON_DIR" >&2
    echo "if an older version of the patch is there: git -C $MICROPYTHON_DIR checkout -- py" >&2
    exit 1
  }
  echo "applied $(basename "$p")"
done
