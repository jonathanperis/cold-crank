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

CONCEPT_COUNT="$(find "$ROOT/docs/concepts/assets" -maxdepth 1 -name '*_turnaround.jpg' | wc -l | tr -d ' ')"
if [[ "$CONCEPT_COUNT" -lt 49 ]]; then
  echo "ERROR: expected >=49 canonical concept turnaround sheets in docs/concepts/assets/, found $CONCEPT_COUNT" >&2
  exit 1
fi
echo "PASS m4_concept_sheets count=$CONCEPT_COUNT"

echo "[Godot] Using: $GODOT_BIN ($("$GODOT_BIN" --version))"
echo "[Godot 1/2] Importing project & registering GDExtension + M4 GLBs..."
"$GODOT_BIN" --headless --path "$ROOT/src/game" --import --quit

echo "[Godot 2/2] Running M4 headless asset & rig verification..."
OUT_LOG="$ROOT/artifacts/m4-verify.log"
mkdir -p "$ROOT/artifacts"
"$GODOT_BIN" --headless --path "$ROOT/src/game" --script res://scripts/verify_m4_headless.gd 2>&1 | tee "$OUT_LOG"

grep -q "M4_GODOT_VERIFY_OK" "$OUT_LOG"
if grep -qE '^ERROR:|^SCRIPT ERROR:|^SHADER ERROR:|Parse Error:|^USER ERROR:|FATAL|Unrecognized UID|Can'\''t find file' "$OUT_LOG"; then
  echo "ERROR: Godot emitted runtime/script errors during M4 verification." >&2
  exit 1
fi
echo "M4_ALL_CHECKS_PASSED"
