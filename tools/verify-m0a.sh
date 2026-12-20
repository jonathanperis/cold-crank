#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

USE_NUGET_TOOL=1
if [[ -n "${CSHARPC_BIN:-}" ]]; then
  USE_NUGET_TOOL=0
fi

EXTRA_CSHARPC_FLAGS=()
if [[ "$(uname -s)" == "Darwin" ]]; then
  LLVM18_BIN=""
  if command -v brew >/dev/null 2>&1; then
    LLVM18_PREFIX="$(brew --prefix llvm@18 2>/dev/null || true)"
    if [[ -n "$LLVM18_PREFIX" && -x "$LLVM18_PREFIX/bin/clang" ]]; then
      LLVM18_BIN="$LLVM18_PREFIX/bin"
    fi
  fi
  if [[ -n "$LLVM18_BIN" ]]; then
    export PATH="$LLVM18_BIN:$PATH"
  else
    echo "Note: llvm@18 clang not installed; passing --no-runtime-lto (install via 'brew install llvm@18' for full runtime LTO)."
    EXTRA_CSHARPC_FLAGS+=("--no-runtime-lto")
  fi
  if [[ -z "${SDKROOT:-}" ]] && command -v xcrun >/dev/null 2>&1; then
    export SDKROOT="$(xcrun --sdk macosx --show-sdk-path)"
  fi
fi

OUT_DIR="$ROOT/artifacts/m0a"
mkdir -p "$OUT_DIR"

EXE_NAME="simtests"
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) EXE_NAME="simtests.exe" ;;
esac

echo "[1/5] Restoring dotnet local tools (csharpc from NuGet.org)..."
if [[ "$USE_NUGET_TOOL" -eq 1 ]]; then
  dotnet tool restore
else
  echo "Skipping tool restore because CSHARPC_BIN=$CSHARPC_BIN is set."
fi

echo "[2/5] Building ColdCrank.sln (Release)..."
dotnet build ColdCrank.sln -c Release --nologo

echo "[3/5] Running dotnet reference suite..."
dotnet run --no-build --project src/ColdCrank.SimTests/ColdCrank.SimTests.csproj -c Release > "$OUT_DIR/dotnet.out"
cat "$OUT_DIR/dotnet.out"

echo "[4/5] Compiling native binary with csharpc (-O2)..."
if [[ "$USE_NUGET_TOOL" -eq 1 ]]; then
  dotnet tool run csharpc -- src/ColdCrank.SimTests/ColdCrank.SimTests.csproj -c Release -O2 ${EXTRA_CSHARPC_FLAGS[@]+"${EXTRA_CSHARPC_FLAGS[@]}"} -o "$OUT_DIR/$EXE_NAME"
else
  "$CSHARPC_BIN" src/ColdCrank.SimTests/ColdCrank.SimTests.csproj -c Release -O2 ${EXTRA_CSHARPC_FLAGS[@]+"${EXTRA_CSHARPC_FLAGS[@]}"} -o "$OUT_DIR/$EXE_NAME"
fi

BIN_SIZE="$(wc -c < "$OUT_DIR/$EXE_NAME" | tr -d ' ')"
echo "Native binary: $OUT_DIR/$EXE_NAME (${BIN_SIZE} bytes)"

echo "[5/5] Running native binary & checking byte-for-byte parity..."
"$OUT_DIR/$EXE_NAME" > "$OUT_DIR/csharpc.out"
cat "$OUT_DIR/csharpc.out"

diff -u "$OUT_DIR/dotnet.out" "$OUT_DIR/csharpc.out"
echo "PARITY_OK: dotnet and csharpc native outputs match byte for byte."
