#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

SKIP_BUILD=0
RELEASE_MODE=0
ALLOW_DIRTY=0
for arg in "$@"; do
  case "$arg" in
    --skip-build) SKIP_BUILD=1 ;;
    --release) RELEASE_MODE=1 ;;
    --allow-dirty) ALLOW_DIRTY=1 ;;
    *)
      echo "ERROR: unknown argument: $arg (expected --skip-build, --release, or --allow-dirty)" >&2
      exit 1
      ;;
  esac
done

GIT_DIRTY_OUT="$(git status --porcelain 2>/dev/null || echo dirty)"
GIT_DIRTY=0
[[ -n "$GIT_DIRTY_OUT" ]] && GIT_DIRTY=1
if [[ "$RELEASE_MODE" -eq 1 && "$GIT_DIRTY" -ne 0 && "$ALLOW_DIRTY" -eq 0 ]]; then
  echo "ERROR: --release requires a clean git working tree (pass --allow-dirty to override)." >&2
  exit 1
fi

if [[ "$RELEASE_MODE" -eq 1 ]]; then
  python3 - "${STEAM_APP_ID:-}" <<'PY'
import sys
val = sys.argv[1]
if not val.isdigit() or val.startswith("0"):
    print("ERROR: --release requires a real positive numeric STEAM_APP_ID.", file=sys.stderr)
    sys.exit(1)
n = int(val)
if n == 480 or n < 1 or n > 0xFFFFFFFF:
    print(f"ERROR: --release rejected invalid/Spacewar STEAM_APP_ID={val}.", file=sys.stderr)
    sys.exit(1)
PY
fi

if [[ "$SKIP_BUILD" -eq 0 ]]; then
  if [[ "$RELEASE_MODE" -eq 1 && "$(uname -s)" == "Linux" ]]; then
    bash "$ROOT/tools/build-gdextension-sniper.sh"
  else
    bash "$ROOT/tools/build-gdextension.sh"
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

# Copy & strictly verify all license & third-party font notices in the depot.
for lf in LICENSE LICENSE-ASSETS LICENSE-MIT LICENSE-APACHE; do
  if [[ ! -s "$ROOT/$lf" ]]; then
    echo "ERROR: required license file missing or empty: $ROOT/$lf" >&2
    exit 1
  fi
  cp -f "$ROOT/$lf" "$STAGE_DIR/licenses/$lf"
done
for ff in OFL.txt DejaVu-LICENSE.txt; do
  if [[ ! -s "$ROOT/src/game/assets/fonts/$ff" ]]; then
    echo "ERROR: required font license file missing or empty: $ROOT/src/game/assets/fonts/$ff" >&2
    exit 1
  fi
  cp -f "$ROOT/src/game/assets/fonts/$ff" "$STAGE_DIR/licenses/$ff"
done
for tf in GODOT-LICENSE.txt csharpc-THIRD-PARTY-NOTICES.md dotnet-runtime-LICENSE.TXT dotnet-runtime-THIRD-PARTY-NOTICES.TXT roslyn-LICENSE.TXT; do
  if [[ ! -s "$ROOT/docs/licenses/$tf" ]]; then
    echo "ERROR: required third-party license file missing or empty: $ROOT/docs/licenses/$tf" >&2
    exit 1
  fi
  cp -f "$ROOT/docs/licenses/$tf" "$STAGE_DIR/licenses/$tf"
done

# Never ship Spacewar 480 or any invalid/dev steam_appid.txt in --release depots!
rm -f "$STAGE_DIR/steam_appid.txt"
if [[ "$RELEASE_MODE" -eq 0 && -n "${STEAM_APP_ID:-}" ]]; then
  if [[ "${STEAM_APP_ID}" =~ ^[1-9][0-9]*$ && "${STEAM_APP_ID}" != "480" ]] && (( STEAM_APP_ID <= 4294967295 )); then
    printf "%s\n" "$STEAM_APP_ID" > "$STAGE_DIR/steam_appid.txt"
  else
    echo "WARN: ignoring invalid/480 dev STEAM_APP_ID=${STEAM_APP_ID}" >&2
  fi
fi

if [[ "$RID" == "linux-x64" ]] && [[ "$RELEASE_MODE" -eq 1 ]]; then
  if ! command -v readelf >/dev/null 2>&1 || ! command -v objdump >/dev/null 2>&1; then
    echo "ERROR: --release requires readelf and objdump to verify ELF portability (SONAME / DT_RELR / DT_NEEDED / GLIBC <= 2.31 / SIMD)." >&2
    exit 1
  fi
  RELR_DUMP="$(readelf -d "$LIB_PATH")"
  SONAME_LINE="$(printf '%s\n' "$RELR_DUMP" | grep 'SONAME' || true)"
  if [[ "$SONAME_LINE" != *"[libcoldcrank.so]"* ]]; then
    echo "ERROR: --release rejected missing/invalid SONAME in $LIB_PATH: [$SONAME_LINE]" >&2
    exit 1
  fi
  if printf '%s\n' "$RELR_DUMP" | grep -qE 'RPATH|RUNPATH'; then
    echo "ERROR: --release rejected RPATH/RUNPATH in $LIB_PATH" >&2
    exit 1
  fi
  RELR_COUNT="$(printf '%s\n' "$RELR_DUMP" | grep -c 'RELR' || true)"
  if [[ "$RELR_COUNT" -ne 0 ]]; then
    echo "ERROR: --release rejected DT_RELR in $LIB_PATH (count=$RELR_COUNT)" >&2
    exit 1
  fi
  NEEDED_LIBS="$(printf '%s\n' "$RELR_DUMP" | awk '/\(NEEDED\)/ { gsub(/^.*\[|\].*$/, ""); print }')"
  while IFS= read -r nlib; do
    [[ -z "$nlib" ]] && continue
    case "$nlib" in
      libm.so.6|libpthread.so.0|libdl.so.2|librt.so.1|libc.so.6|ld-linux-x86-64.so.2|libgcc_s.so.1|libstdc++.so.6) ;;
      *)
        echo "ERROR: --release rejected non-allowlisted DT_NEEDED library in $LIB_PATH: $nlib" >&2
        exit 1
        ;;
    esac
  done <<< "$NEEDED_LIBS"
  SYMS_DUMP="$(readelf --dyn-syms -W "$LIB_PATH")"
  VER_DUMP="$(readelf -V "$LIB_PATH")"
  if printf '%s\n%s\n' "$SYMS_DUMP" "$VER_DUMP" | grep -q 'GLIBC_PRIVATE'; then
    echo "ERROR: --release rejected GLIBC_PRIVATE reference in $LIB_PATH" >&2
    exit 1
  fi
  HIGH_GLIBC="$(printf '%s\n%s\n' "$SYMS_DUMP" "$VER_DUMP" | grep -E 'GLIBC_2\.(3[2-9]|[4-9][0-9])|GLIBC_[3-9]' || true)"
  if [[ -n "$HIGH_GLIBC" ]]; then
    echo "ERROR: --release rejected symbols/VERNEED exceeding GLIBC_2.31 in $LIB_PATH" >&2
    echo "$HIGH_GLIBC" >&2
    exit 1
  fi
  DISASM="$(objdump -d "$LIB_PATH")"
  ZMM_COUNT="$(printf '%s\n' "$DISASM" | grep -c '%zmm' || true)"
  YMM_COUNT="$(printf '%s\n' "$DISASM" | grep -c '%ymm' || true)"
  if (( ZMM_COUNT > 40 || YMM_COUNT > 60 )); then
    echo "ERROR: --release rejected unexpected SIMD density (zmm=$ZMM_COUNT>40 or ymm=$YMM_COUNT>60)" >&2
    exit 1
  fi
fi

EXPORTED=0
GODOT_BIN="${GODOT_BIN:-$(command -v godot || command -v godot4 || true)}"
TEMPLATE_LINUX="${XDG_DATA_HOME:-$HOME/.local/share}/godot/export_templates/4.7.2.stable/linux_release.x86_64"
if [[ "$RID" == "linux-x64" ]] && [[ -n "$GODOT_BIN" ]] && [[ -x "$TEMPLATE_LINUX" ]]; then
  echo "Exporting real Linux/SteamOS release binary via $GODOT_BIN..."
  EXP_OUT="$("$GODOT_BIN" --headless --path "$ROOT/src/game" --export-release "Linux/SteamOS (linux-x64)" "$STAGE_DIR/coldcrank.x86_64" 2>&1)" || {
    echo "$EXP_OUT" >&2
    echo "ERROR: godot --export-release failed!" >&2
    exit 1
  }
  echo "$EXP_OUT"
  if echo "$EXP_OUT" | grep -E '^ERROR:|^SCRIPT ERROR:|^SHADER ERROR:|Parse Error:|^USER ERROR:|FATAL|Unrecognized UID|Can'\''t find file'; then
    echo "ERROR: godot --export-release logged ERROR/SCRIPT ERROR/SHADER ERROR/Parse Error/USER ERROR/FATAL/UID errors!" >&2
    exit 1
  fi
  if [[ -e "$STAGE_DIR/libcoldcrank.so" ]]; then
    if cmp -s "$STAGE_DIR/libcoldcrank.so" "$STAGE_DIR/bin/libcoldcrank.so"; then
      rm -f "$STAGE_DIR/libcoldcrank.so"
    else
      echo "ERROR: mismatched duplicate native library found at depot root ($STAGE_DIR/libcoldcrank.so); expected only bin/libcoldcrank.so!" >&2
      exit 1
    fi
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
    if echo "$SMOKE_OUT" | grep -E '^ERROR:|^SCRIPT ERROR:|^SHADER ERROR:|Parse Error:|^USER ERROR:|FATAL|Unrecognized UID|Can'\''t find file'; then
      echo "$SMOKE_OUT" >&2
      echo "ERROR: exported Linux binary logged script/shader/resource/FATAL errors!" >&2
      exit 1
    fi
    python3 - "$STAGE_DIR/coldcrank.pck" <<'PY'
import os, re, struct, sys
pck_path = sys.argv[1]
pck_size = os.path.getsize(pck_path)
pat = re.compile(r"(?:^|/)verify_[^/]*\.(?:gd|gdc|remap|uid)$")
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
    if fmt_ver > 4:
        print(f"ERROR: unsupported PCK fmt_ver={fmt_ver} (>4)", file=sys.stderr)
        sys.exit(1)
    file_base = 0
    if fmt_ver >= 3:
        flags = struct.unpack("<I", read_exact(f, 4))[0]
        if flags & 0x1:
            print("ERROR: encrypted PCK directory unsupported", file=sys.stderr)
            sys.exit(1)
        file_base = struct.unpack("<Q", read_exact(f, 8))[0]
        dir_offset = struct.unpack("<Q", read_exact(f, 8))[0]
        if dir_offset < 40 or dir_offset >= pck_size:
            print(f"ERROR: invalid PCK dir_offset {dir_offset} (size={pck_size})", file=sys.stderr)
            sys.exit(1)
        f.seek(dir_offset)
    elif fmt_ver == 2:
        flags = struct.unpack("<I", read_exact(f, 4))[0]
        if flags & 0x1:
            print("ERROR: encrypted PCK directory unsupported", file=sys.stderr)
            sys.exit(1)
        file_base = struct.unpack("<Q", read_exact(f, 8))[0]
        read_exact(f, 16 * 4)
    else:
        read_exact(f, 16 * 4)
    file_count = struct.unpack("<I", read_exact(f, 4))[0]
    if file_count == 0 or file_count > 20000:
        print(f"ERROR: unreasonable PCK file_count={file_count}", file=sys.stderr)
        sys.exit(1)
    seen_paths = set()
    for _ in range(file_count):
        plen = struct.unpack("<I", read_exact(f, 4))[0]
        if plen <= 0 or plen > 4096:
            print(f"ERROR: unreasonable PCK path len {plen}", file=sys.stderr)
            sys.exit(1)
        raw_p = read_exact(f, plen).rstrip(b"\x00").decode("utf-8", "replace")
        e_off, e_sz = struct.unpack("<QQ", read_exact(f, 16))
        read_exact(f, 16) # md5
        eflags = struct.unpack("<I", read_exact(f, 4))[0] if fmt_ver >= 2 else 0
        if eflags & 0x1:
            print(f"ERROR: encrypted PCK entry forbidden: {raw_p}", file=sys.stderr)
            sys.exit(1)
        abs_end = file_base + e_off + e_sz
        if e_off < 0 or e_sz < 0 or abs_end > pck_size:
            print(f"ERROR: PCK entry out of bounds: {raw_p} end={abs_end}/{pck_size}", file=sys.stderr)
            sys.exit(1)
        norm_p = raw_p.removeprefix("res://").lstrip("/")
        seen_paths.add(norm_p)
        if pat.search(norm_p):
            hits.append(raw_p)
if hits:
    print("ERROR: test script leaked into GDPC directory table:", sorted(hits), file=sys.stderr)
    sys.exit(1)
required_any = [
    ("project.binary",),
    ("localization/strings.en.translation",),
    ("localization/strings.pt_BR.translation",),
    ("localization/strings.es.translation",),
    ("localization/strings.de.translation",),
    ("assets/fonts/OFL.txt",),
    ("assets/fonts/DejaVu-LICENSE.txt",),
    ("bin/coldcrank.gdextension",),
    ("scripts/main.gdc", "scripts/main.gd"),
]
for group in required_any:
    if not any(g in seen_paths for g in group):
        print(f"ERROR: required runtime PCK entry missing: {group}", file=sys.stderr)
        sys.exit(1)
print(f"PCK_EXCLUDE_VERIFY_OK fmt=v{fmt_ver} entries={file_count} hits=0")
PY
    SMOKE_LOG="$(find "$SMOKE_UD" -name 'coldcrank.log' | head -n 1 || true)"
    if [[ -z "$SMOKE_LOG" ]] || ! grep -q "Initialized ColdCrankSimBridge" "$SMOKE_LOG"; then
      echo "$SMOKE_OUT" >&2
      echo "ERROR: exported Linux binary did not confirm ColdCrankSimBridge initialization!" >&2
      exit 1
    fi
    if grep -E 'ERROR:|SHADER ERROR:|Parse Error:|FATAL:' "$SMOKE_LOG"; then
      echo "$SMOKE_OUT" >&2
      echo "ERROR: exported Linux binary coldcrank.log contained ERROR/SHADER ERROR/Parse Error/FATAL lines!" >&2
      exit 1
    fi
    rm -rf "$SMOKE_UD"
    SMOKE_UD=""
    trap - EXIT
    EXPORTED=1
    echo "LINUX_EXPORT_SMOKE_OK path=$STAGE_DIR/coldcrank.x86_64 bridge=verified"
  fi
fi
if [[ "$RELEASE_MODE" -eq 1 && "$EXPORTED" -ne 1 ]]; then
  echo "ERROR: --release requires a verified binary export (EXPORTED=1) for RID=$RID." >&2
  exit 1
fi

sha256_file() {
  sha256sum "$1" 2>/dev/null | awk '{print $1}' || shasum -a 256 "$1" | awk '{print $1}'
}

NATIVE_BYTES="$(wc -c < "$LIB_PATH" | tr -d ' ')"
NATIVE_SHA256="$(sha256_file "$LIB_PATH")"
GIT_COMMIT="$(git rev-parse HEAD 2>/dev/null || echo unknown)"
GIT_DIRTY_BOOL="false"
[[ "$GIT_DIRTY" -ne 0 ]] && GIT_DIRTY_BOOL="true"
EXPORTED_BOOL="false"
PCK_SHA256=""
BIN_SHA256=""
if [[ "$EXPORTED" -eq 1 ]]; then
  EXPORTED_BOOL="true"
  [[ -f "$STAGE_DIR/coldcrank.pck" ]] && PCK_SHA256="$(sha256_file "$STAGE_DIR/coldcrank.pck")"
  [[ -f "$STAGE_DIR/coldcrank.x86_64" ]] && BIN_SHA256="$(sha256_file "$STAGE_DIR/coldcrank.x86_64")"
fi
LIC_JSON="$(python3 - "$STAGE_DIR/licenses" <<'PY'
import hashlib, json, os, sys
d = sys.argv[1]
out = {}
for name in sorted(os.listdir(d)):
    p = os.path.join(d, name)
    if os.path.isfile(p):
        with open(p, "rb") as f:
            out[name] = hashlib.sha256(f.read()).hexdigest()
print(json.dumps(out))
PY
)"
GLB_BYTES="$(find "$ROOT/src/game/assets/meshes" -maxdepth 1 -name '*.glb' -exec cat {} + | wc -c | tr -d ' ')"
TEX_BYTES="$(find "$ROOT/src/game/assets/textures" -maxdepth 1 -name '*.png' -exec cat {} + | wc -c | tr -d ' ')"
WAV_BYTES="$(find "$ROOT/src/game/assets/audio" -maxdepth 1 -name '*.wav' -exec cat {} + | wc -c | tr -d ' ')"

cat > "$STAGE_DIR/depot_manifest.json" <<EOF
{
  "rid": "$RID",
  "gitCommit": "$GIT_COMMIT",
  "gitDirty": $GIT_DIRTY_BOOL,
  "nativeLibrary": "$LIB_NAME",
  "nativeBytes": $NATIVE_BYTES,
  "nativeSha256": "$NATIVE_SHA256",
  "pckSha256": "$PCK_SHA256",
  "binarySha256": "$BIN_SHA256",
  "licensesSha256": $LIC_JSON,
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
