#!/usr/bin/env bash
# Inspect a PES 2017 Xbox 360 ISO, or build the native ARM64 APK when its
# default.xex matches the exact executable supported by the pinned recompiler.
# Game inputs and generated PPC files stay in the ignored upstream working tree.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM="$ROOT/vendor/pes2017-recomp"
ANDROID="$UPSTREAM/android"
EXPECTED_XEX_SHA256="b914ec9a1abb3a9b42a64255b6aa8ff27312da126f7c18f8c880106b832779e6"

usage() {
  cat <<'EOF'
Usage:
  tools/build-from-iso.sh /path/to/your/PES-2017.iso
  tools/build-from-iso.sh --inspect /path/to/your/PES-2017.iso

--inspect extracts the ISO and reports the default.xex SHA-256 without
starting the PPC recompiler or Android build. The ISO filename is unrestricted.
EOF
}

fail() { echo "error: $*" >&2; exit 1; }

MODE="build"
if [[ $# -eq 2 && "$1" == "--inspect" ]]; then
  MODE="inspect"
  ISO_INPUT="$2"
elif [[ $# -eq 1 ]]; then
  ISO_INPUT="$1"
else
  usage >&2
  exit 2
fi

ISO="$(realpath "$ISO_INPUT")"
[[ -f "$ISO" ]] || fail "ISO not found: $ISO"
[[ -s "$ISO" ]] || fail "ISO is empty"
command -v extract-xiso >/dev/null || fail "extract-xiso is required to unpack the Xbox 360 ISO"
if ! command -v sha256sum >/dev/null && ! command -v shasum >/dev/null; then
  fail "sha256sum or shasum is required"
fi

WORK="$(mktemp -d "${TMPDIR:-/tmp}/pes17-iso.XXXXXX")"
cleanup() { rm -rf "$WORK"; }
trap cleanup EXIT

EXTRACT_DIR="$WORK/extracted"
mkdir -p "$EXTRACT_DIR"
echo "==> Extracting the supplied Xbox 360 ISO"
extract-xiso -x -d "$EXTRACT_DIR" "$ISO"

XEX_CANDIDATES=()
while IFS= read -r -d '' candidate; do
  XEX_CANDIDATES+=("$candidate")
done < <(find "$EXTRACT_DIR" -type f -iname 'default.xex' -print0)
if [[ ${#XEX_CANDIDATES[@]} -eq 0 ]]; then
  fail "ISO does not contain a default.xex"
fi
if [[ ${#XEX_CANDIDATES[@]} -ne 1 ]]; then
  echo "error: expected one default.xex, found ${#XEX_CANDIDATES[@]}:" >&2
  printf '  %s\n' "${XEX_CANDIDATES[@]}" >&2
  fail "cannot safely choose between multiple executables"
fi

XEX="${XEX_CANDIDATES[0]}"
GAME_DIR="$(dirname "$XEX")"
if command -v sha256sum >/dev/null; then
  ACTUAL_XEX_SHA256="$(sha256sum "$XEX" | awk '{print tolower($1)}')"
else
  ACTUAL_XEX_SHA256="$(shasum -a 256 "$XEX" | awk '{print tolower($1)}')"
fi

echo
echo "ISO:                 $ISO"
echo "Executable:          ${XEX#"$EXTRACT_DIR"/}"
echo "default.xex SHA-256: $ACTUAL_XEX_SHA256"
if [[ "$ACTUAL_XEX_SHA256" == "$EXPECTED_XEX_SHA256" ]]; then
  echo "Profile:             SUPPORTED — pinned Europe/PAL executable"
else
  echo "Profile:             NOT SUPPORTED by the current native build profile"
fi

if [[ "$MODE" == "inspect" ]]; then
  echo
  echo "Inspection complete. No game code or APK was built."
  exit 0
fi

if [[ "$ACTUAL_XEX_SHA256" != "$EXPECTED_XEX_SHA256" ]]; then
  echo >&2
  echo "This ISO contains a different executable from the one the pinned" >&2
  echo "PES recompiler was analyzed against. A separate title profile and" >&2
  echo "generated-code validation are required; changing the filename or" >&2
  echo "disabling this check would not make the game compatible." >&2
  exit 3
fi

[[ -e "$UPSTREAM/.git" ]] || fail "initialize submodules first: git submodule update --init --recursive"
[[ -x "$UPSTREAM/build.sh" ]] || fail "upstream build.sh is missing or not executable"
[[ -x "$ANDROID/gradlew" ]] || fail "upstream Gradle wrapper is missing"
command -v cmake >/dev/null || fail "cmake is required"
command -v ninja >/dev/null || fail "ninja is required"
command -v clang >/dev/null || fail "clang is required"
command -v clang++ >/dev/null || fail "clang++ is required"
command -v python3 >/dev/null || fail "python3 is required"
command -v file >/dev/null || fail "file is required"
command -v java >/dev/null || fail "JDK 17 is required"

PES_REV="$(git -C "$UPSTREAM" rev-parse HEAD)"
FUSION_REV="$(git -C "$ROOT/vendor/fusionhud" rev-parse HEAD)"
[[ "$PES_REV" == "8dd109b38f875774275e259550d066cefd618da0" ]] || fail "unexpected PES runtime revision: $PES_REV"
[[ "$FUSION_REV" == "0d05bb950e0ef6fd47308c382bd3d22b5c180a88" ]] || fail "unexpected FusionHUD revision: $FUSION_REV"

PREBUILT="$WORK/prebuilt"
mkdir -p "$PREBUILT/arm64-v8a"

# Do not reuse an executable or decoded PE left by a build of another region/version.
mkdir -p "$UPSTREAM/pes"
cp "$XEX" "$UPSTREAM/pes/default.xex"
rm -f "$UPSTREAM/pes/default.pe"
if command -v sha256sum >/dev/null; then
  STAGED_XEX_SHA256="$(sha256sum "$UPSTREAM/pes/default.xex" | awk '{print tolower($1)}')"
else
  STAGED_XEX_SHA256="$(shasum -a 256 "$UPSTREAM/pes/default.xex" | awk '{print tolower($1)}')"
fi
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
    matches = [name for name in names if name == "lib/arm64-v8a/libpes17.so"]
    if len(matches) != 1:
        raise SystemExit("APK verification failed: expected exactly one ARM64 libpes17.so")
    if not any("ic_launcher" in name for name in names):
        raise SystemExit("APK verification failed: launcher icon resources are missing")
print("APK verified: ARM64 native PES runtime and launcher icon are packaged.")
PY

echo
echo "BUILD SUCCESS: $APK"
echo "Input ISO: $ISO"
echo "Executable SHA-256: $ACTUAL_XEX_SHA256"
