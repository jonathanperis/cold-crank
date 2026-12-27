#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! dotnet --list-runtimes 2>/dev/null | grep -qE '^Microsoft\.NETCore\.App 11\.[0-9]+\.[0-9]+ \['; then
  if [[ -x "$HOME/.dotnet11/dotnet" ]]; then
    export DOTNET_ROOT="$HOME/.dotnet11"
    export PATH="$HOME/.dotnet11:$PATH"
  fi
fi

echo "[1/3] Restoring dotnet local tools..."
dotnet tool restore

EXTRA_CSHARPC_ARGS=""
CC_WRAPPER_DIR=""
TMP_DIR=""
STAGE_OUT=""
trap '[[ -n "$TMP_DIR" ]] && rm -rf "$TMP_DIR"; [[ -n "$STAGE_OUT" ]] && rm -rf "$STAGE_OUT"; [[ -n "$CC_WRAPPER_DIR" ]] && rm -rf "$CC_WRAPPER_DIR"' EXIT
if [[ "$(uname -s)" == "Linux" ]]; then
  CC_WRAPPER_DIR="$(mktemp -d)"
  REAL_CLANG="$(command -v clang-18 || command -v clang || true)"
  if [[ -z "$REAL_CLANG" ]]; then
    echo "ERROR: clang-18 or clang is required on Linux." >&2
    exit 1
  fi
  cat > "$CC_WRAPPER_DIR/cc_no_relr.sh" <<EOF
#!/usr/bin/env bash
args=()
is_compile=0
is_probe=0
for a in "\$@"; do
  case "\$a" in
    *pack-relative-relocs*) continue ;;
    -c|-S|-E) is_compile=1; args+=("\$a") ;;
    -v|--version|-dumpmachine|-print-*) is_probe=1; args+=("\$a") ;;
    *) args+=("\$a") ;;
  esac
done
if [[ "\$is_probe" -eq 1 ]]; then
  exec "$REAL_CLANG" "\${args[@]}"
elif [[ "\$is_compile" -eq 1 ]]; then
  exec "$REAL_CLANG" -D_GNU_SOURCE "\${args[@]}"
else
  exec "$REAL_CLANG" "\${args[@]}" -Wl,-z,nopack-relative-relocs
fi
EOF
  chmod +x "$CC_WRAPPER_DIR/cc_no_relr.sh"
  export CSHARPC_CC="$CC_WRAPPER_DIR/cc_no_relr.sh"
  EXTRA_CSHARPC_ARGS="--cpu x86-64 --linker-arg -Wl,-soname,libcoldcrank.so"
  if [[ -n "${COLDCRANK_EXTRA_CSHARPC_ARGS:-}" ]]; then
    EXTRA_CSHARPC_ARGS="$EXTRA_CSHARPC_ARGS $COLDCRANK_EXTRA_CSHARPC_ARGS"
  fi
elif [[ "$(uname -s)" == "Darwin" ]]; then
  LLVM18_PREFIX=""
  if command -v brew >/dev/null 2>&1; then
    CANDIDATE_PREFIX="$(brew --prefix llvm@18 2>/dev/null || true)"
    if [[ -n "$CANDIDATE_PREFIX" && -x "$CANDIDATE_PREFIX/bin/clang" ]]; then
      LLVM18_PREFIX="$CANDIDATE_PREFIX"
    fi
  fi
  if [[ -n "$LLVM18_PREFIX" ]]; then
    export PATH="$LLVM18_PREFIX/bin:$PATH"
    if [[ -z "${CSHARPC_LIBLLVM:-}" && -f "$LLVM18_PREFIX/lib/libLLVM.dylib" ]]; then
      export CSHARPC_LIBLLVM="$LLVM18_PREFIX/lib/libLLVM.dylib"
    fi
  else
    EXTRA_CSHARPC_ARGS="--no-runtime-lto"
    echo "Note: llvm@18 clang not installed; passing --no-runtime-lto."
    if [[ -z "${CSHARPC_LIBLLVM:-}" ]]; then
      NUGET_ROOT="${NUGET_PACKAGES:-$HOME/.nuget/packages}"
      for search_root in \
        "$NUGET_ROOT/csharpc.osx-arm64/0.2.1-alpha" \
        "$NUGET_ROOT/csharpc.sdk/0.2.1-alpha" \
        "$HOME/.dotnet/tools"; do
        if [[ -d "$search_root" ]]; then
          FOUND_LLVM="$(find "$search_root" -maxdepth 6 -name 'libLLVM*.dylib' 2>/dev/null | head -n 1 || true)"
          if [[ -n "$FOUND_LLVM" ]]; then
            export CSHARPC_LIBLLVM="$FOUND_LLVM"
            echo "Note: using bundled CSHARPC_LIBLLVM=$CSHARPC_LIBLLVM"
            break
          fi
        fi
      done
    fi
  fi
  if [[ -z "${SDKROOT:-}" ]] && command -v xcrun >/dev/null 2>&1; then
    export SDKROOT="$(xcrun --sdk macosx --show-sdk-path)"
  fi
fi

OUT_DIR="$ROOT/src/game/bin"
mkdir -p "$OUT_DIR"

LIB_NAME="libcoldcrank.so"
IS_WIN=0
case "$(uname -s)" in
  Darwin) LIB_NAME="libcoldcrank.dylib" ;;
  MINGW*|MSYS*|CYGWIN*)
    LIB_NAME="coldcrank.dll"
    IS_WIN=1
    ;;
esac

OUT_DIR_ARG="$OUT_DIR"
if [[ "$IS_WIN" -eq 1 ]] && command -v cygpath >/dev/null 2>&1; then
  OUT_DIR_ARG="$(cygpath -w "$OUT_DIR")"
fi

if [[ -n "$EXTRA_CSHARPC_ARGS" ]]; then
  export CsharpcArgs="$EXTRA_CSHARPC_ARGS"
fi

echo "[2/3] Publishing ColdCrank.GdExtension (NativeLib=Shared via Csharpc.Sdk)..."
STAGE_OUT="$(mktemp -d "$OUT_DIR/.stage.XXXXXX")"
STAGE_OUT_ARG="$STAGE_OUT"
if [[ "$IS_WIN" -eq 1 ]] && command -v cygpath >/dev/null 2>&1; then
  STAGE_OUT_ARG="$(cygpath -w "$STAGE_OUT")"
fi
dotnet publish src/ColdCrank.GdExtension/ColdCrank.GdExtension.csproj -c Release -p:PublishCsharpc=true -o "$STAGE_OUT_ARG" --nologo
if [[ ! -f "$STAGE_OUT/$LIB_NAME" ]]; then
  echo "ERROR: expected native library not found at $STAGE_OUT/$LIB_NAME" >&2
  ls -la "$STAGE_OUT" >&2
  rm -rf "$STAGE_OUT"
  exit 1
fi
mv -f "$STAGE_OUT/$LIB_NAME" "$OUT_DIR/$LIB_NAME"
rm -rf "$STAGE_OUT"

LIB_PATH="$OUT_DIR/$LIB_NAME"

LIB_SIZE="$(wc -c < "$LIB_PATH" | tr -d ' ')"
echo "Native GDExtension: $LIB_PATH (${LIB_SIZE} bytes)"

echo "[3/3] Smoke-testing C-ABI dynamic load & coldcrank_gdextension_init export..."
TMP_DIR="$(mktemp -d)"

cat > "$TMP_DIR/dlopen_test.c" <<'EOF'
#include <stdio.h>
#ifdef _WIN32
#include <windows.h>
int main(int argc, char **argv) {
    if (argc < 2) return 2;
    HMODULE h = LoadLibraryA(argv[1]);
    if (!h) {
        fprintf(stderr, "LoadLibraryA failed (error %lu): %s\n", GetLastError(), argv[1]);
        return 1;
    }
    FARPROC fn = GetProcAddress(h, "coldcrank_gdextension_init");
    if (!fn) {
        fprintf(stderr, "GetProcAddress(coldcrank_gdextension_init) failed\n");
        FreeLibrary(h);
        return 1;
    }
    printf("GDEXT_DLOPEN_OK symbol=coldcrank_gdextension_init addr=%p\n", (void*)fn);
    return 0;
}
#else
#include <dlfcn.h>
int main(int argc, char **argv) {
    if (argc < 2) return 2;
    void *h = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (!h) {
        fprintf(stderr, "dlopen failed: %s\n", dlerror());
        return 1;
    }
    void *fn = dlsym(h, "coldcrank_gdextension_init");
    if (!fn) {
        fprintf(stderr, "dlsym(coldcrank_gdextension_init) failed: %s\n", dlerror());
        return 1;
    }
    printf("GDEXT_DLOPEN_OK symbol=coldcrank_gdextension_init addr=%p\n", fn);
    return 0;
}
#endif
EOF

TEST_LIB_ARG="$LIB_PATH"
TEST_BIN="$TMP_DIR/dlopen_test"
if [[ "$IS_WIN" -eq 1 ]]; then
  TEST_BIN="$TMP_DIR/dlopen_test.exe"
  if command -v cygpath >/dev/null 2>&1; then
    TEST_LIB_ARG="$(cygpath -w "$LIB_PATH")"
  fi
  clang -O1 "$TMP_DIR/dlopen_test.c" -o "$TEST_BIN"
elif [[ "$(uname -s)" == "Linux" ]]; then
  "${REAL_CLANG:-clang}" -O1 "$TMP_DIR/dlopen_test.c" -o "$TEST_BIN" -ldl
else
  clang -O1 "$TMP_DIR/dlopen_test.c" -o "$TEST_BIN"
fi

"$TEST_BIN" "$TEST_LIB_ARG"

if [[ "$(uname -s)" == "Linux" ]]; then
  if [[ "${COLDCRANK_STRICT_GLIBC231:-0}" == "1" ]] && { ! command -v objdump >/dev/null 2>&1 || ! command -v readelf >/dev/null 2>&1; }; then
    echo "ERROR: objdump and readelf are required when COLDCRANK_STRICT_GLIBC231=1." >&2
    exit 1
  fi
fi
if [[ "$(uname -s)" == "Linux" ]] && command -v objdump >/dev/null 2>&1 && command -v readelf >/dev/null 2>&1; then
  ZMM_COUNT="$(objdump -d "$LIB_PATH" | grep -c 'zmm' || true)"
  YMM_COUNT="$(objdump -d "$LIB_PATH" | grep -c 'ymm' || true)"
  DYN_DUMP="$(readelf -d "$LIB_PATH")"
  VER_DUMP="$(readelf -V "$LIB_PATH")"
  RELR_COUNT="$(printf '%s\n' "$DYN_DUMP" | grep -c 'RELR' || true)"
  SONAME_LINE="$(printf '%s\n' "$DYN_DUMP" | grep 'SONAME' || true)"
  RPATH_LINE="$(printf '%s\n' "$DYN_DUMP" | grep -E 'RPATH|RUNPATH' || true)"
  MAX_GLIBC="$(printf '%s\n' "$VER_DUMP" | grep -oE 'GLIBC_[0-9]+\.[0-9]+(\.[0-9]+)?' | sort -Vu | tail -n 1 || true)"
  echo "ELF_AUDIT zmm=$ZMM_COUNT ymm=$YMM_COUNT relr=$RELR_COUNT soname=[$SONAME_LINE] max_glibc=$MAX_GLIBC"
  if [[ "$SONAME_LINE" != *"[libcoldcrank.so]"* ]]; then
    echo "ERROR: expected SONAME [libcoldcrank.so], got [$SONAME_LINE]!" >&2
    exit 1
  fi
  if [[ -n "$RPATH_LINE" ]]; then
    echo "ERROR: unexpected RPATH/RUNPATH in $LIB_PATH: $RPATH_LINE" >&2
    exit 1
  fi
  if [[ "$ZMM_COUNT" -gt 40 || "$YMM_COUNT" -gt 60 ]]; then
    echo "ERROR: unexpected non-baseline AVX/AVX2/AVX-512 instructions (zmm=$ZMM_COUNT ymm=$YMM_COUNT)!" >&2
    exit 1
  fi
  if [[ "${COLDCRANK_STRICT_GLIBC231:-0}" == "1" ]]; then
    if [[ "$RELR_COUNT" -ne 0 ]]; then
      echo "ERROR: DT_RELR found (breaks glibc < 2.36 / SteamOS sniper)!" >&2
      exit 1
    fi
    HIGH_GLIBC="$(printf '%s\n%s\n' "$(readelf --dyn-syms -W "$LIB_PATH")" "$VER_DUMP" | grep -E 'GLIBC_2\.(3[2-9]|[4-9][0-9])|GLIBC_[3-9]|GLIBC_PRIVATE' || true)"
    if [[ -n "$HIGH_GLIBC" ]]; then
      echo "ERROR: symbols/VERNEED exceed GLIBC_2.31 or use GLIBC_PRIVATE:" >&2
      echo "$HIGH_GLIBC" >&2
      exit 1
    fi
    NEEDED_LIBS="$(printf '%s\n' "$DYN_DUMP" | awk '/\(NEEDED\)/ { gsub(/^.*\[|\].*$/, ""); print }')"
    while IFS= read -r nlib; do
      [[ -z "$nlib" ]] && continue
      case "$nlib" in
        libm.so.6|libpthread.so.0|libdl.so.2|librt.so.1|libc.so.6|ld-linux-x86-64.so.2|libgcc_s.so.1) ;;
        *)
          echo "ERROR: non-allowlisted DT_NEEDED library in $LIB_PATH: $nlib" >&2
          exit 1
          ;;
      esac
    done <<< "$NEEDED_LIBS"
  elif [[ "$RELR_COUNT" -ne 0 ]]; then
    echo "WARN: host linker emitted DT_RELR / $MAX_GLIBC (set COLDCRANK_STRICT_GLIBC231=1 in debian:11 sniper release builds; csharpc zmm/ymm stubs are XCR0-guarded)."
  fi
fi
