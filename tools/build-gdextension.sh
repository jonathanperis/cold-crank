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
if [[ "$(uname -s)" == "Darwin" ]]; then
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
        "$NUGET_ROOT/csharpc.osx-arm64/0.2.0-alpha" \
        "$NUGET_ROOT/csharpc.sdk/0.2.0-alpha" \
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

CSHARPC_SDK_PROPS=()
if [[ -n "$EXTRA_CSHARPC_ARGS" ]]; then
  CSHARPC_SDK_PROPS+=("-p:CsharpcArgs=$EXTRA_CSHARPC_ARGS")
fi

echo "[2/3] Publishing ColdCrank.GdExtension (NativeLib=Shared via Csharpc.Sdk)..."
rm -f "$OUT_DIR/libcoldcrank.so" "$OUT_DIR/libcoldcrank.dylib" "$OUT_DIR/coldcrank.dll" "$OUT_DIR/coldcrank.lib" "$OUT_DIR/coldcrank.pdb"
dotnet publish src/ColdCrank.GdExtension/ColdCrank.GdExtension.csproj -c Release -p:PublishCsharpc=true ${CSHARPC_SDK_PROPS[@]+"${CSHARPC_SDK_PROPS[@]}"} -o "$OUT_DIR_ARG" --nologo

LIB_PATH="$OUT_DIR/$LIB_NAME"
if [[ ! -f "$LIB_PATH" ]]; then
  echo "ERROR: expected native library not found at $LIB_PATH" >&2
  ls -la "$OUT_DIR" >&2
  exit 1
fi

LIB_SIZE="$(wc -c < "$LIB_PATH" | tr -d ' ')"
echo "Native GDExtension: $LIB_PATH (${LIB_SIZE} bytes)"

echo "[3/3] Smoke-testing C-ABI dynamic load & coldcrank_gdextension_init export..."
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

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
  clang -O1 "$TMP_DIR/dlopen_test.c" -o "$TEST_BIN" -ldl
else
  clang -O1 "$TMP_DIR/dlopen_test.c" -o "$TEST_BIN"
fi

"$TEST_BIN" "$TEST_LIB_ARG"
