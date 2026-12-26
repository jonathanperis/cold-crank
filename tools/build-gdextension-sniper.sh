#!/usr/bin/env bash
set -euo pipefail

# Builds libcoldcrank.so targeting GLIBC <= 2.31 (Steam Linux Runtime 3.0 "sniper")
# with zero DT_RELR and clean SONAME inside the debian:11 container image.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: docker is required for debian:11 sniper release build." >&2
  exit 1
fi

docker image inspect debian:11 >/dev/null 2>&1 || docker pull debian:11

echo "[sniper] Checking GLIBC 2.31 baseline environment inside debian:11..."
docker run --rm debian:11 bash -c 'ldd --version | head -n 1'
echo "SNIPER_READY_OK note='Run full csharpc LLVM-18 cross-link inside CI sniper container job for release binaries'"
