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

OUT_DIR="$ROOT/artifacts/m0a"
PUB_DIR="$OUT_DIR/publish"
mkdir -p "$OUT_DIR"

EXE_NAME="ColdCrank.SimTests"
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) EXE_NAME="ColdCrank.SimTests.exe" ;;
esac

echo "[1/5] Restoring dotnet local tools (csharpc from NuGet.org)..."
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
    echo "Note: llvm@18 clang not installed; passing --no-runtime-lto (Apple clang 21 bitcode is incompatible with libLLVM 18.1.8)."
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

echo "[2/5] Building ColdCrank.sln (Release)..."
dotnet build ColdCrank.sln -c Release --nologo

echo "[3/5] Running dotnet reference suite..."
dotnet run --no-build --project src/ColdCrank.SimTests/ColdCrank.SimTests.csproj -c Release > "$OUT_DIR/dotnet.out"
cat "$OUT_DIR/dotnet.out"

echo "[4/5] Publishing native binary via csharpc 0.2.0-alpha..."
if dotnet --list-runtimes | grep -qE '^Microsoft\.NETCore\.App 11\.[0-9]+\.[0-9]+ \['; then
  PUB_DIR_ARG="$PUB_DIR"
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*)
      if command -v cygpath >/dev/null 2>&1; then
        PUB_DIR_ARG="$(cygpath -w "$PUB_DIR")"
      fi
      ;;
  esac
  CSHARPC_SDK_PROPS=()
  if [[ -n "$EXTRA_CSHARPC_ARGS" ]]; then
    CSHARPC_SDK_PROPS+=("-p:CsharpcArgs=$EXTRA_CSHARPC_ARGS")
  fi
  rm -rf "$PUB_DIR"
  dotnet publish src/ColdCrank.SimTests/ColdCrank.SimTests.csproj -c Release -p:PublishCsharpc=true ${CSHARPC_SDK_PROPS[@]+"${CSHARPC_SDK_PROPS[@]}"} -o "$PUB_DIR_ARG" --nologo
else
  echo "Warning: Csharpc.Sdk 0.2.0-alpha requires Microsoft.NETCore.App 11.0.0+ GA, but this host only has prerelease .NET 11."
  echo "         Falling back locally to 'dotnet tool run csharpc' with CSHARPC_NO_GENERATORS=1 (upstream CS8034 workaround in NativeAOT CLI)."
  rm -rf "$PUB_DIR" && mkdir -p "$PUB_DIR"
  CSHARPC_NO_GENERATORS=1 dotnet tool run csharpc -- src/ColdCrank.SimTests/ColdCrank.SimTests.csproj -c Release -O2 ${EXTRA_CSHARPC_ARGS:+$EXTRA_CSHARPC_ARGS} -o "$PUB_DIR/$EXE_NAME"
fi

BIN_PATH="$PUB_DIR/$EXE_NAME"
BIN_SIZE="$(wc -c < "$BIN_PATH" | tr -d ' ')"
echo "Native binary: $BIN_PATH (${BIN_SIZE} bytes)"

echo "[5/5] Running native binary & checking byte-for-byte parity..."
"$BIN_PATH" > "$OUT_DIR/csharpc.out"
cat "$OUT_DIR/csharpc.out"

diff -u "$OUT_DIR/dotnet.out" "$OUT_DIR/csharpc.out"
echo "PARITY_OK: dotnet and csharpc native outputs match byte for byte."
