#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

bash "$ROOT_DIR/tools/package-steam-depot.sh"

if command -v godot >/dev/null 2>&1; then
  GODOT_BIN="godot"
elif command -v godot4 >/dev/null 2>&1; then
  GODOT_BIN="godot4"
else
  echo "ERROR: godot not found in PATH." >&2
  exit 1
fi

echo "[Godot] Running M9 1940s Audio Bank & 3-OS Steam Packaging verification..."
OUT="$("$GODOT_BIN" --headless --path src/game --script res://scripts/verify_m9_headless.gd 2>&1)"
echo "$OUT"
if echo "$OUT" | grep -qE "^ERROR:|^SCRIPT ERROR:|^SHADER ERROR:|Parse Error:|^USER ERROR:|FATAL|Unrecognized UID|Can't find file|M9_VERIFY_FAIL"; then
  echo "ERROR: Godot M9 verification reported errors." >&2
  exit 1
fi
if ! echo "$OUT" | grep -q "M9_GODOT_VERIFY_OK"; then
  echo "ERROR: M9_GODOT_VERIFY_OK marker missing." >&2
  exit 1
fi
echo "M9_ALL_CHECKS_PASSED"
