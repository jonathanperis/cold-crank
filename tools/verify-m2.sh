#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

bash "$ROOT/tools/build-gdextension.sh"

GODOT_BIN="${GODOT_BIN:-}"
if [[ -z "$GODOT_BIN" ]]; then
  if command -v godot >/dev/null 2>&1; then
    GODOT_BIN="godot"
  elif command -v godot4 >/dev/null 2>&1; then
    GODOT_BIN="godot4"
  else
    echo "ERROR: godot / godot4 not found on PATH (set GODOT_BIN)." >&2
    exit 1
  fi
fi

echo "[Godot] Using: $GODOT_BIN ($("$GODOT_BIN" --version))"
echo "[Godot 1/2] Importing project & registering GDExtension..."
"$GODOT_BIN" --headless --path "$ROOT/src/game" --import --quit

echo "[Godot 2/2] Running M2 headless verification script..."
OUT_LOG="$ROOT/artifacts/m2-verify.log"
mkdir -p "$ROOT/artifacts"
"$GODOT_BIN" --headless --path "$ROOT/src/game" --script res://scripts/verify_m2_headless.gd 2>&1 | tee "$OUT_LOG"

grep -q "M2_GODOT_VERIFY_OK" "$OUT_LOG"
if grep -qE '^ERROR:|^SCRIPT ERROR:|^SHADER ERROR:|Parse Error:|^USER ERROR:|FATAL|Unrecognized UID|Can'\''t find file' "$OUT_LOG"; then
  echo "ERROR: Godot emitted runtime/script errors during M2 verification." >&2
  exit 1
fi
echo "M2_ALL_CHECKS_PASSED"
