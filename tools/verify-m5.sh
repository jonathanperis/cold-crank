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

echo "[Godot] Running M5 Frontier Warfare, Trains, Rivals & Diplomacy verification..."
OUT="$("$GODOT_BIN" --headless --path src/game --script res://scripts/verify_m5_headless.gd 2>&1)"
echo "$OUT"
if echo "$OUT" | grep -qE "^ERROR:|^SCRIPT ERROR:|^SHADER ERROR:|Parse Error:|^USER ERROR:|FATAL|Unrecognized UID|Can't find file|M5_VERIFY_FAIL"; then
  echo "ERROR: Godot M5 verification reported errors." >&2
  exit 1
fi
if ! echo "$OUT" | grep -q "M5_GODOT_VERIFY_OK"; then
  echo "ERROR: M5_GODOT_VERIFY_OK marker missing." >&2
  exit 1
fi
echo "M5_ALL_CHECKS_PASSED"
