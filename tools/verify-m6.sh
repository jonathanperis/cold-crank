#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

bash tools/build-gdextension.sh

if command -v godot >/dev/null 2>&1; then
  GODOT_BIN="godot"
elif command -v godot4 >/dev/null 2>&1; then
  GODOT_BIN="godot4"
else
  echo "ERROR: godot not found in PATH." >&2
  exit 1
fi

echo "[Godot] Running M6 Steam UX, Disk Saves, Settings & Achievements verification..."
OUT="$("$GODOT_BIN" --headless --path src/game --script res://scripts/verify_m6_headless.gd 2>&1)"
echo "$OUT"
if echo "$OUT" | grep -qE "^ERROR:|^SCRIPT ERROR:|^SHADER ERROR:|Parse Error:|^USER ERROR:|FATAL|Unrecognized UID|Can't find file|M6_VERIFY_FAIL"; then
  echo "ERROR: Godot M6 verification reported errors." >&2
  exit 1
fi
if ! echo "$OUT" | grep -q "M6_GODOT_VERIFY_OK"; then
  echo "ERROR: M6_GODOT_VERIFY_OK marker missing." >&2
  exit 1
fi
echo "M6_ALL_CHECKS_PASSED"
