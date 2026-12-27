#!/usr/bin/env bash
set -euo pipefail

# Builds libcoldcrank.so strictly targeting GLIBC <= 2.31 (Steam Linux Runtime 3.0 "sniper")
# with zero DT_RELR, clean SONAME, and verified dlopen inside a debian:11 container.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: docker is required for debian:11 sniper release build." >&2
  exit 1
fi
if ! command -v file >/dev/null 2>&1; then
  echo "ERROR: file utility is required for debian:11 sniper release build." >&2
  exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 is required for debian:11 sniper release build." >&2
  exit 1
fi

SNIPER_IMAGE="debian@sha256:6f519a81440354a85eb592c5f32109ab80605f6b892455983a6f618bf87fabe9"
docker image inspect "$SNIPER_IMAGE" >/dev/null 2>&1 || docker pull "$SNIPER_IMAGE"

SYSROOT="${COLDCRANK_SNIPER_SYSROOT:-${XDG_CACHE_HOME:-$HOME/.cache}/coldcrank-debian11-sysroot}"
if [[ -z "$SYSROOT" || "$SYSROOT" =~ [[:space:]] ]]; then
  echo "ERROR: invalid or unsafe COLDCRANK_SNIPER_SYSROOT: [$SYSROOT]" >&2
  exit 1
fi
SYSROOT="$(python3 -c '
import os, sys
raw = sys.argv[1]
root = os.path.realpath(sys.argv[2])
home = os.path.realpath(os.path.expanduser("~"))
cache = os.path.realpath(os.environ.get("XDG_CACHE_HOME", os.path.join(home, ".cache")))
p = os.path.realpath(raw)
forbidden = {"/", "/tmp", "/home", "/usr", "/var", "/etc", "/opt", "/bin", "/lib", "/lib64", home, root, cache}
if p in forbidden or len(p) < 8:
    sys.exit(f"ERROR: forbidden COLDCRANK_SNIPER_SYSROOT canonical path: {p}")
allowed_bases = (cache.rstrip("/") + "/", "/tmp/", os.path.join(root, "artifacts").rstrip("/") + "/")
if not any(p.startswith(b) for b in allowed_bases):
    sys.exit(f"ERROR: COLDCRANK_SNIPER_SYSROOT must live inside cache, /tmp/, or artifacts/: {p}")
print(p)
' "$SYSROOT" "$ROOT")"
READY_SENTINEL="$SYSROOT/.ready"
if [[ ! -f "$READY_SENTINEL" || ! -f "$SYSROOT/usr/include/stdio.h" || ! -f "$SYSROOT/lib/x86_64-linux-gnu/libc.so.6" ]]; then
  echo "[sniper] Extracting Debian 11 (GLIBC 2.31) sysroot -> $SYSROOT ..."
  rm -rf "$SYSROOT"
  mkdir -p "$SYSROOT"
  CID="$(docker create "$SNIPER_IMAGE" bash -c '
    set -euo pipefail
    printf "deb http://archive.debian.org/debian bullseye main\ndeb http://archive.debian.org/debian-security bullseye-security main\n" > /etc/apt/sources.list
    apt-get -o Acquire::Check-Valid-Until=false update -qq
    DEBIAN_FRONTEND=noninteractive apt-get -o Acquire::Check-Valid-Until=false install -y -qq --no-install-recommends libc6-dev libgcc-10-dev >/dev/null
    mkdir -p /sysroot_out/lib /sysroot_out/lib64 /sysroot_out/usr/lib
    cp -a /lib/x86_64-linux-gnu /sysroot_out/lib/
    cp -a /lib64/* /sysroot_out/lib64/
    cp -a /usr/include /sysroot_out/usr/
    cp -a /usr/lib/x86_64-linux-gnu /sysroot_out/usr/lib/
    cp -a /usr/lib/gcc /sysroot_out/usr/lib/
    rm -rf /var/lib/apt/lists/*
  ')"
  trap 'docker rm -f "$CID" >/dev/null 2>&1 || true' EXIT
  docker start -a "$CID"
  docker cp "$CID:/sysroot_out/." "$SYSROOT/"
  docker rm -f "$CID" >/dev/null 2>&1 || true
  trap - EXIT
  # Ensure relative linker-script paths resolve cleanly inside --sysroot
  for ls_file in "$SYSROOT/usr/lib/x86_64-linux-gnu/libc.so" "$SYSROOT/usr/lib/x86_64-linux-gnu/libm.so" "$SYSROOT/usr/lib/x86_64-linux-gnu/libpthread.so"; do
    if [[ -f "$ls_file" ]] && file "$ls_file" | grep -qi text; then
      sed -i 's| /lib/x86_64-linux-gnu/| |g; s| /usr/lib/x86_64-linux-gnu/| |g' "$ls_file"
    fi
  done
fi

# Idempotently relativize absolute symlinks inside the sysroot (repairs cached sysroots too).
python3 - "$SYSROOT" <<'PY'
import os, sys
sysroot = os.path.abspath(sys.argv[1])
ld_link = os.path.join(sysroot, "lib64", "ld-linux-x86-64.so.2")
ld_target = os.path.join(sysroot, "lib", "x86_64-linux-gnu", "ld-2.31.so")
if os.path.lexists(ld_link) and os.path.exists(ld_target):
    rel = os.path.relpath(ld_target, os.path.dirname(ld_link))
    if os.path.islink(ld_link) and os.readlink(ld_link) != rel:
        os.unlink(ld_link)
        os.symlink(rel, ld_link)
for sub in ("lib", "lib64", "usr/lib"):
    base = os.path.join(sysroot, sub)
    if not os.path.isdir(base):
        continue
    for dp, _, fns in os.walk(base):
        for fn in fns:
            p = os.path.join(dp, fn)
            if not os.path.islink(p):
                continue
            tgt = os.readlink(p)
            if tgt.startswith(("/lib/", "/lib64/", "/usr/")):
                abs_in_sys = os.path.join(sysroot, tgt.lstrip("/"))
                if os.path.lexists(abs_in_sys):
                    rel = os.path.relpath(abs_in_sys, dp)
                    os.unlink(p)
                    os.symlink(rel, p)
PY
if [[ -f "$SYSROOT/usr/lib/x86_64-linux-gnu/libc.so" ]] && file "$SYSROOT/usr/lib/x86_64-linux-gnu/libc.so" | grep -qi text; then
  python3 - "$SYSROOT/usr/lib/x86_64-linux-gnu/libc.so" <<'PY'
import re, sys
p = sys.argv[1]
txt = open(p, "r").read()
fixed = re.sub(r'(?:\.\.+/|\.\./)*/*lib64/ld-linux-x86-64\.so\.2', '../../../lib64/ld-linux-x86-64.so.2', txt)
if fixed != txt:
    open(p, "w").write(fixed)
PY
fi
touch "$READY_SENTINEL"

echo "[sniper] Verifying sysroot GLIBC baseline..."
docker run --rm "$SNIPER_IMAGE" bash -c 'ldd --version | head -n 1'

# Cross-link using Debian 11 sysroot + libgcc_s + pthread + dl with zero DT_RELR and strict GLIBC <= 2.31 gate!
export CSHARPC_SYSROOT="$SYSROOT"
export COLDCRANK_STRICT_GLIBC231=1
export COLDCRANK_EXTRA_CSHARPC_ARGS="--sysroot $SYSROOT --linker-arg -B$SYSROOT/usr/lib/gcc/x86_64-linux-gnu/10 --linker-arg -L$SYSROOT/usr/lib/gcc/x86_64-linux-gnu/10 --linker-arg -L$SYSROOT/usr/lib/x86_64-linux-gnu --linker-arg -L$SYSROOT/lib/x86_64-linux-gnu --linker-arg -lpthread --linker-arg -ldl"

bash "$ROOT/tools/build-gdextension.sh"

echo "[sniper] Running real dlopen + dlsym smoke test inside debian:11 (GLIBC 2.31)..."
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
cat > "$TMP_DIR/dlopen_sniper.c" <<'EOF'
#include <stdio.h>
#include <dlfcn.h>
int main(int argc, char **argv) {
    if (argc < 2) return 2;
    void *h = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (!h) {
        fprintf(stderr, "debian11 dlopen failed: %s\n", dlerror());
        return 1;
    }
    void *fn = dlsym(h, "coldcrank_gdextension_init");
    if (!fn) {
        fprintf(stderr, "debian11 dlsym failed: %s\n", dlerror());
        return 1;
    }
    printf("SNIPER_DEBIAN11_DLOPEN_OK symbol=coldcrank_gdextension_init addr=%p\n", fn);
    return 0;
}
EOF
REAL_CLANG="$(command -v clang-18 || command -v clang || true)"
if [[ -z "$REAL_CLANG" ]]; then
  echo "ERROR: clang-18 or clang is required for sniper dlopen check." >&2
  exit 1
fi
"$REAL_CLANG" -O1 --sysroot="$SYSROOT" \
  -B"$SYSROOT/usr/lib/gcc/x86_64-linux-gnu/10" \
  -L"$SYSROOT/usr/lib/gcc/x86_64-linux-gnu/10" \
  -L"$SYSROOT/usr/lib/x86_64-linux-gnu" \
  -L"$SYSROOT/lib/x86_64-linux-gnu" \
  -Wl,-z,nopack-relative-relocs \
  "$TMP_DIR/dlopen_sniper.c" -o "$TMP_DIR/dlopen_sniper" -ldl

docker run --rm \
  -v "$ROOT/src/game/bin/libcoldcrank.so:/test/libcoldcrank.so:ro" \
  -v "$TMP_DIR/dlopen_sniper:/test/dlopen_sniper:ro" \
  "$SNIPER_IMAGE" /test/dlopen_sniper /test/libcoldcrank.so
echo "SNIPER_BUILD_VERIFIED_OK"
