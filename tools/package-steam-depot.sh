#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

SKIP_BUILD=0
if [[ "${1:-}" == "--skip-build" ]]; then
  SKIP_BUILD=1
fi

if [[ "$SKIP_BUILD" -eq 0 ]]; then
  bash "$ROOT/tools/build-gdextension.sh"
fi

RID="linux-x64"
LIB_NAME="libcoldcrank.so"
case "$(uname -s)" in
  Darwin)
    RID="osx-arm64"
    LIB_NAME="libcoldcrank.dylib"
    ;;
  MINGW*|MSYS*|CYGWIN*)
    RID="win-x64"
    LIB_NAME="coldcrank.dll"
    ;;
esac

LIB_PATH="$ROOT/src/game/bin/$LIB_NAME"
GDEXT_FILE="$ROOT/src/game/bin/coldcrank.gdextension"
PRESETS_FILE="$ROOT/src/game/export_presets.cfg"
LOCALE_FILE="$ROOT/src/game/localization/strings.csv"

for req in "$LIB_PATH" "$GDEXT_FILE" "$PRESETS_FILE" "$LOCALE_FILE"; do
  if [[ ! -s "$req" ]]; then
    echo "ERROR: required depot file missing or empty: $req" >&2
    exit 1
  fi
done

for target in "win-x64" "linux-x64" "osx-arm64"; do
  if ! grep -q "$target" "$PRESETS_FILE"; then
    echo "ERROR: export_presets.cfg missing Steam target: $target" >&2
    exit 1
  fi
done

GLB_COUNT="$(find "$ROOT/src/game/assets/meshes" -maxdepth 1 -name '*.glb' | wc -l | tr -d ' ')"
TEX_COUNT="$(find "$ROOT/src/game/assets/textures" -maxdepth 1 -name '*.png' | wc -l | tr -d ' ')"
WAV_COUNT="$(find "$ROOT/src/game/assets/audio" -maxdepth 1 -name '*.wav' | wc -l | tr -d ' ')"

if [[ "$GLB_COUNT" -lt 49 ]]; then
  echo "ERROR: expected >=49 GLB meshes, found $GLB_COUNT" >&2
  exit 1
fi
if [[ "$TEX_COUNT" -lt 5 ]]; then
  echo "ERROR: expected >=5 PBR PNG textures, found $TEX_COUNT" >&2
  exit 1
fi
if [[ "$WAV_COUNT" -lt 14 ]]; then
  echo "ERROR: expected >=14 WAV audio files, found $WAV_COUNT" >&2
  exit 1
fi

STAGE_DIR="$ROOT/artifacts/steam-depot/$RID"
mkdir -p "$STAGE_DIR/bin"
cp -f "$LIB_PATH" "$STAGE_DIR/bin/$LIB_NAME"
cp -f "$GDEXT_FILE" "$STAGE_DIR/bin/coldcrank.gdextension"
printf "480\n" > "$STAGE_DIR/steam_appid.txt"

NATIVE_BYTES="$(wc -c < "$LIB_PATH" | tr -d ' ')"
GLB_BYTES="$(find "$ROOT/src/game/assets/meshes" -maxdepth 1 -name '*.glb' -exec cat {} + | wc -c | tr -d ' ')"
TEX_BYTES="$(find "$ROOT/src/game/assets/textures" -maxdepth 1 -name '*.png' -exec cat {} + | wc -c | tr -d ' ')"
WAV_BYTES="$(find "$ROOT/src/game/assets/audio" -maxdepth 1 -name '*.wav' -exec cat {} + | wc -c | tr -d ' ')"

cat > "$STAGE_DIR/depot_manifest.json" <<EOF
{
  "rid": "$RID",
  "nativeLibrary": "$LIB_NAME",
  "nativeBytes": $NATIVE_BYTES,
  "glbCount": $GLB_COUNT,
  "glbBytes": $GLB_BYTES,
  "pbrTextureCount": $TEX_COUNT,
  "pbrTextureBytes": $TEX_BYTES,
  "wavAudioCount": $WAV_COUNT,
  "wavAudioBytes": $WAV_BYTES,
  "steamTargetsDeclared": ["win-x64", "linux-x64", "osx-arm64"]
}
EOF

echo "STEAM_DEPOT_STAGE_OK rid=$RID glb=$GLB_COUNT tex=$TEX_COUNT wav=$WAV_COUNT native_bytes=$NATIVE_BYTES"
