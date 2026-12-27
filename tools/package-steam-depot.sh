#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

SKIP_BUILD=0
RELEASE_MODE=0
for arg in "$@"; do
  case "$arg" in
    --skip-build) SKIP_BUILD=1 ;;
    --release) RELEASE_MODE=1 ;;
    *)
      echo "ERROR: unknown argument: $arg (expected --skip-build or --release)" >&2
      exit 1
      ;;
  esac
done

if [[ "$SKIP_BUILD" -eq 0 ]]; then
  bash "$ROOT/tools/build-gdextension.sh"
fi

if [[ "$RELEASE_MODE" -eq 1 ]]; then
  if [[ ! "${STEAM_APP_ID:-}" =~ ^[1-9][0-9]*$ || "${STEAM_APP_ID}" == "480" ]]; then
    echo "ERROR: --release requires a real numeric STEAM_APP_ID (Spacewar 480, empty, or non-numeric is forbidden)." >&2
    exit 1
  fi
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

if [[ "$GLB_COUNT" -lt 47 ]]; then
  echo "ERROR: expected >=47 GLB meshes, found $GLB_COUNT" >&2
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
rm -rf "$STAGE_DIR"
mkdir -p "$STAGE_DIR/bin" "$STAGE_DIR/licenses"
cp -f "$LIB_PATH" "$STAGE_DIR/bin/$LIB_NAME"
cp -f "$GDEXT_FILE" "$STAGE_DIR/bin/coldcrank.gdextension"

# Copy full license & third-party font notices into the depot.
for lf in LICENSE LICENSE-ASSETS LICENSE-MIT LICENSE-APACHE; do
  [[ -f "$ROOT/$lf" ]] && cp -f "$ROOT/$lf" "$STAGE_DIR/licenses/$lf"
done
for ff in OFL.txt DejaVu-LICENSE.txt; do
  [[ -f "$ROOT/src/game/assets/fonts/$ff" ]] && cp -f "$ROOT/src/game/assets/fonts/$ff" "$STAGE_DIR/licenses/$ff"
done

# Never ship Spacewar 480 or any invalid/dev steam_appid.txt in --release depots!
rm -f "$STAGE_DIR/steam_appid.txt"
if [[ "$RELEASE_MODE" -eq 0 && -n "${STEAM_APP_ID:-}" ]]; then
  if [[ "${STEAM_APP_ID}" =~ ^[1-9][0-9]*$ && "${STEAM_APP_ID}" != "480" ]]; then
    printf "%s\n" "$STEAM_APP_ID" > "$STAGE_DIR/steam_appid.txt"
  else
    echo "WARN: ignoring invalid/480 dev STEAM_APP_ID=${STEAM_APP_ID}" >&2
  fi
fi

if [[ "$RID" == "linux-x64" ]] && [[ "$RELEASE_MODE" -eq 1 ]]; then
  if ! command -v readelf >/dev/null 2>&1; then
    echo "ERROR: --release requires readelf to verify ELF portability (SONAME / DT_RELR / GLIBC <= 2.31)." >&2
    exit 1
  fi
  RELR_DUMP="$(readelf -d "$LIB_PATH")"
  SONAME_LINE="$(printf '%s\n' "$RELR_DUMP" | grep 'SONAME' || true)"
  if [[ "$SONAME_LINE" != *"[libcoldcrank.so]"* ]]; then
    echo "ERROR: --release rejected missing/invalid SONAME in $LIB_PATH: [$SONAME_LINE]" >&2
    exit 1
  fi
  RELR_COUNT="$(printf '%s\n' "$RELR_DUMP" | grep -c 'RELR' || true)"
  if [[ "$RELR_COUNT" -ne 0 ]]; then
    echo "ERROR: --release rejected DT_RELR in $LIB_PATH (count=$RELR_COUNT)" >&2
    exit 1
  fi
  SYMS_DUMP="$(readelf --dyn-syms -W "$LIB_PATH")"
  VER_DUMP="$(readelf -V "$LIB_PATH")"
  HIGH_GLIBC="$(printf '%s\n%s\n' "$SYMS_DUMP" "$VER_DUMP" | grep -E 'GLIBC_2\.(3[2-9]|[4-9][0-9])|GLIBC_[3-9]' || true)"
  if [[ -n "$HIGH_GLIBC" ]]; then
    echo "ERROR: --release rejected symbols/VERNEED exceeding GLIBC_2.31 in $LIB_PATH" >&2
    echo "$HIGH_GLIBC" >&2
    exit 1
  fi
fi

EXPORTED=0
TEMPLATE_LINUX="$HOME/.local/share/godot/export_templates/4.7.2.stable/linux_release.x86_64"
if [[ "$RID" == "linux-x64" ]] && command -v godot >/dev/null 2>&1 && [[ -x "$TEMPLATE_LINUX" ]]; then
  echo "Exporting real Linux/SteamOS release binary..."
  EXP_OUT="$(godot --headless --path "$ROOT/src/game" --export-release "Linux/SteamOS (linux-x64)" "$STAGE_DIR/coldcrank.x86_64" 2>&1)" || {
    echo "$EXP_OUT" >&2
    echo "ERROR: godot --export-release failed!" >&2
    exit 1
  }
  echo "$EXP_OUT"
  if echo "$EXP_OUT" | grep -E '^ERROR:|^SCRIPT ERROR:|^USER ERROR:|FATAL'; then
    echo "ERROR: godot --export-release logged ERROR/SCRIPT ERROR/USER ERROR/FATAL!" >&2
    exit 1
  fi
  if [[ ! -f "$STAGE_DIR/coldcrank.pck" ]]; then
    echo "ERROR: expected exported PCK missing: $STAGE_DIR/coldcrank.pck" >&2
    exit 1
  fi
  if [[ -x "$STAGE_DIR/coldcrank.x86_64" ]]; then
    SMOKE_UD="$(mktemp -d)"
    trap 'rm -rf "${SMOKE_UD:-}"' EXIT
    mkdir -p "$SMOKE_UD/data" "$SMOKE_UD/cfg" "$SMOKE_UD/cache"
    SMOKE_OUT="$(XDG_DATA_HOME="$SMOKE_UD/data" XDG_CONFIG_HOME="$SMOKE_UD/cfg" XDG_CACHE_HOME="$SMOKE_UD/cache" timeout 30 "$STAGE_DIR/coldcrank.x86_64" --headless --quit-after 5 2>&1)" || {
      echo "$SMOKE_OUT" >&2
      echo "ERROR: exported Linux binary smoke test failed!" >&2
      exit 1
    }
    if echo "$SMOKE_OUT" | grep -E '^ERROR:|^SCRIPT ERROR:|^USER ERROR:|FATAL|Unrecognized UID|Can'\''t find file'; then
      echo "$SMOKE_OUT" >&2
      echo "ERROR: exported Linux binary logged script/resource/FATAL errors!" >&2
      exit 1
    fi
    python3 - "$STAGE_DIR/coldcrank.pck" <<'PY'
import os, re, struct, sys
pck_path = sys.argv[1]
pck_size = os.path.getsize(pck_path)
pat = re.compile(r"(?:^|/)verify_[^/]*\.(?:gd|gdc|remap)$")
hits = []
def read_exact(f, n):
    if n < 0 or f.tell() + n > pck_size:
        print(f"ERROR: truncated PCK reading {n} bytes at {f.tell()}/{pck_size}", file=sys.stderr)
        sys.exit(1)
    b = f.read(n)
    if len(b) != n:
        print(f"ERROR: short read in PCK ({len(b)}/{n})", file=sys.stderr)
        sys.exit(1)
    return b
with open(pck_path, "rb") as f:
    magic = read_exact(f, 4)
    if magic != b"GDPC":
        print(f"ERROR: invalid PCK magic: {magic!r}", file=sys.stderr)
        sys.exit(1)
    fmt_ver, _vmaj, _vmin, _vpat = struct.unpack("<IIII", read_exact(f, 16))
    if fmt_ver >= 3:
        flags = struct.unpack("<I", read_exact(f, 4))[0]
        if flags & 0x1:
            print("ERROR: encrypted PCK directory unsupported", file=sys.stderr)
            sys.exit(1)
        _file_base = struct.unpack("<Q", read_exact(f, 8))[0]
        dir_offset = struct.unpack("<Q", read_exact(f, 8))[0]
        if dir_offset >= pck_size:
            print(f"ERROR: invalid PCK dir_offset {dir_offset} >= {pck_size}", file=sys.stderr)
            sys.exit(1)
        f.seek(dir_offset)
    elif fmt_ver == 2:
        flags = struct.unpack("<I", read_exact(f, 4))[0]
        if flags & 0x1:
            print("ERROR: encrypted PCK directory unsupported", file=sys.stderr)
            sys.exit(1)
        _file_base = struct.unpack("<Q", read_exact(f, 8))[0]
        read_exact(f, 16 * 4)
    else:
        read_exact(f, 16 * 4)
    file_count = struct.unpack("<I", read_exact(f, 4))[0]
    for _ in range(file_count):
        plen = struct.unpack("<I", read_exact(f, 4))[0]
        if plen > 4096:
            print(f"ERROR: unreasonable PCK path len {plen}", file=sys.stderr)
            sys.exit(1)
        raw_p = read_exact(f, plen).rstrip(b"\x00").decode("utf-8", "replace")
        # Offset (8) + size (8) + md5 (16) + flags (4 for fmt_ver >= 2)
        read_exact(f, 36 if fmt_ver >= 2 else 32)
        if pat.search(raw_p):
            hits.append(raw_p)
if hits:
    print("ERROR: test script leaked into GDPC directory table:", sorted(hits), file=sys.stderr)
    sys.exit(1)
print(f"PCK_EXCLUDE_VERIFY_OK fmt=v{fmt_ver} entries={file_count} hits=0")
PY
    SMOKE_LOG="$(find "$SMOKE_UD" -name 'coldcrank.log' | head -n 1 || true)"
    if [[ -z "$SMOKE_LOG" ]] || ! grep -q "Initialized ColdCrankSimBridge" "$SMOKE_LOG"; then
      echo "$SMOKE_OUT" >&2
      echo "ERROR: exported Linux binary did not confirm ColdCrankSimBridge initialization!" >&2
      exit 1
    fi
    if grep -E 'ERROR:|FATAL:' "$SMOKE_LOG"; then
      echo "$SMOKE_OUT" >&2
      echo "ERROR: exported Linux binary coldcrank.log contained ERROR/FATAL lines!" >&2
      exit 1
    fi
    rm -rf "$SMOKE_UD"
    SMOKE_UD=""
    trap - EXIT
    EXPORTED=1
    echo "LINUX_EXPORT_SMOKE_OK path=$STAGE_DIR/coldcrank.x86_64 bridge=verified"
  fi
fi
if [[ "$RELEASE_MODE" -eq 1 && "$RID" == "linux-x64" && "$EXPORTED" -ne 1 ]]; then
  echo "ERROR: --release requires a verified Linux binary export (EXPORTED=1)." >&2
  exit 1
fi

NATIVE_BYTES="$(wc -c < "$LIB_PATH" | tr -d ' ')"
NATIVE_SHA256="$(sha256sum "$LIB_PATH" 2>/dev/null | awk '{print $1}' || shasum -a 256 "$LIB_PATH" | awk '{print $1}')"
GIT_COMMIT="$(git rev-parse HEAD 2>/dev/null || echo unknown)"
EXPORTED_BOOL="false"
[[ "$EXPORTED" -eq 1 ]] && EXPORTED_BOOL="true"
GLB_BYTES="$(find "$ROOT/src/game/assets/meshes" -maxdepth 1 -name '*.glb' -exec cat {} + | wc -c | tr -d ' ')"
TEX_BYTES="$(find "$ROOT/src/game/assets/textures" -maxdepth 1 -name '*.png' -exec cat {} + | wc -c | tr -d ' ')"
WAV_BYTES="$(find "$ROOT/src/game/assets/audio" -maxdepth 1 -name '*.wav' -exec cat {} + | wc -c | tr -d ' ')"

cat > "$STAGE_DIR/depot_manifest.json" <<EOF
{
  "rid": "$RID",
  "gitCommit": "$GIT_COMMIT",
  "nativeLibrary": "$LIB_NAME",
  "nativeBytes": $NATIVE_BYTES,
  "nativeSha256": "$NATIVE_SHA256",
  "glbCount": $GLB_COUNT,
  "glbBytes": $GLB_BYTES,
  "pbrTextureCount": $TEX_COUNT,
  "pbrTextureBytes": $TEX_BYTES,
  "wavAudioCount": $WAV_COUNT,
  "wavAudioBytes": $WAV_BYTES,
  "linuxBinaryExported": $EXPORTED_BOOL,
  "steamTargetsDeclared": ["win-x64", "linux-x64", "osx-arm64"]
}
EOF

echo "STEAM_DEPOT_STAGE_OK rid=$RID glb=$GLB_COUNT tex=$TEX_COUNT wav=$WAV_COUNT native_bytes=$NATIVE_BYTES exported=$EXPORTED"
