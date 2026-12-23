#!/usr/bin/env bash
# Build the genuine Europe/PAL ARM64 recompilation from the user's own Xbox 360 ISO.
# Game inputs and generated PPC files stay ignored in the upstream submodule working tree; never commit them.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM="$ROOT/vendor/pes2017-recomp"
ANDROID="$UPSTREAM/android"
EXPECTED_XEX_SHA256="b914ec9a1abb3a9b42a64255b6aa8ff27312da126f7c18f8c880106b832779e6"

usage() {
  echo "Usage: $0 /path/to/your/PES-2017-Europe.iso"
  echo "Optional: PES17_NDK_VERSION, ANDROID_NDK_HOME, ANDROID_HOME, PES17_JOBS"
}

fail() { echo "error: $*" >&2; exit 1; }

[[ $# -eq 1 ]] || { usage >&2; exit 2; }
ISO="$(realpath "$1")"
[[ -f "$ISO" ]] || fail "ISO not found: $ISO"
[[ -s "$ISO" ]] || fail "ISO is empty"
[[ -d "$UPSTREAM/.git" ]] || fail "initialize submodules first: git submodule update --init --recursive"
[[ -x "$UPSTREAM/build.sh" ]] || fail "upstream build.sh is missing or not executable"
[[ -x "$ANDROID/gradlew" ]] || fail "upstream Gradle wrapper is missing"
command -v extract-xiso >/dev/null || fail "extract-xiso is required to unpack the Xbox 360 ISO"
command -v sha256sum >/dev/null || fail "sha256sum is required"
command -v cmake >/dev/null || fail "cmake is required"
command -v ninja >/dev/null || fail "ninja is required"
command -v clang >/dev/null || fail "clang is required"
command -v clang++ >/dev/null || fail "clang++ is required"
command -v python3 >/dev/null || fail "python3 is required"
command -v file >/dev/null || fail "file is required"
command -v java >/dev/null || fail "JDK 17 is required"

# Confirm that the exact upstream commits this integration was written for are checked out.
PES_REV="$(git -C "$UPSTREAM" rev-parse HEAD)"
FUSION_REV="$(git -C "$ROOT/vendor/fusionhud" rev-parse HEAD)"
[[ "$PES_REV" == "8dd109b38f875774275e259550d066cefd618da0" ]] || fail "unexpected PES runtime revision: $PES_REV"
[[ "$FUSION_REV" == "0d05bb950e0ef6fd47308c382bd3d22b5c180a88" ]] || fail "unexpected FusionHUD revision: $FUSION_REV"

WORK="$(mktemp -d "${TMPDIR:-/tmp}/pes17-europe-build.XXXXXX")"
cleanup() { rm -rf "$WORK"; }
trap cleanup EXIT

GAME_DIR="$WORK/game"
PREBUILT="$WORK/prebuilt"
mkdir -p "$GAME_DIR" "$PREBUILT/arm64-v8a"

echo "==> Extracting the supplied Xbox 360 ISO"
extract-xiso -x -d "$GAME_DIR" "$ISO"
XEX="$GAME_DIR/default.xex"
[[ -s "$XEX" ]] || fail "ISO did not contain a root-level default.xex"

ACTUAL_XEX_SHA256="$(sha256sum "$XEX" | awk '{print tolower($1)}')"
if [[ "$ACTUAL_XEX_SHA256" != "$EXPECTED_XEX_SHA256" ]]; then
  echo "Unsupported PES 2017 edition." >&2
  echo "Expected Europe/PAL default.xex SHA-256: $EXPECTED_XEX_SHA256" >&2
  echo "Found:                                  $ACTUAL_XEX_SHA256" >&2
  echo "This project intentionally supports only the exact Europe executable used by the upstream recompilation." >&2
  exit 3
fi
echo "Verified Europe/PAL executable: $ACTUAL_XEX_SHA256"

# build.sh reuses pes/default.xex and pes/default.pe when they already exist.
# Stage the just-verified executable explicitly and invalidate any cached PE so
# a previous build from another region/version cannot leak into this build.
mkdir -p "$UPSTREAM/pes"
cp "$XEX" "$UPSTREAM/pes/default.xex"
rm -f "$UPSTREAM/pes/default.pe"
STAGED_XEX_SHA256="$(sha256sum "$UPSTREAM/pes/default.xex" | awk '{print tolower($1)}')"
[[ "$STAGED_XEX_SHA256" == "$EXPECTED_XEX_SHA256" ]] || fail "staged executable hash changed unexpectedly"

echo "==> Applying the project UI and Android feature integration"
"$ROOT/tools/apply-ui-overlay.sh"

echo "==> Generating PPC C++ and building the native ARM64 runtime"
GAME="$GAME_DIR" JOBS="${PES17_JOBS:-$(getconf _NPROCESSORS_ONLN)}" "$UPSTREAM/build.sh"
NATIVE="$UPSTREAM/build-android/libpes17.so"
[[ -s "$NATIVE" ]] || fail "upstream build did not produce build-android/libpes17.so"
file "$NATIVE" | grep -q 'ARM aarch64' || fail "native library is not ARM64"

cp "$NATIVE" "$PREBUILT/arm64-v8a/libpes17.so"

echo "==> Packaging the real runtime into the Android debug APK"
(
  cd "$ANDROID"
  chmod +x ./gradlew
  ./gradlew --no-daemon -PprebuiltNative="$PREBUILT" :app:assembleDebug
)

APK="$ANDROID/app/build/outputs/apk/debug/app-debug.apk"
[[ -s "$APK" ]] || fail "Gradle did not produce the debug APK"
python3 - "$APK" <<'PY'
import sys
import zipfile

apk = sys.argv[1]
with zipfile.ZipFile(apk) as archive:
    names = archive.namelist()
    matches = [n for n in names if n == "lib/arm64-v8a/libpes17.so"]
    if len(matches) != 1:
        raise SystemExit("APK verification failed: expected exactly one ARM64 libpes17.so")
    if not any("ic_launcher" in n for n in names):
        raise SystemExit("APK verification failed: launcher icon resources are missing")
print("APK verified: ARM64 native PES runtime and launcher icon are packaged.")
PY

echo
echo "BUILD SUCCESS: $APK"
echo "Input ISO: $ISO"
echo "Executable SHA-256: $ACTUAL_XEX_SHA256"
