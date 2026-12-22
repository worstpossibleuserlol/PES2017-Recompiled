#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OVERLAY="$ROOT/ui/android-res"
UPSTREAM="${1:-$ROOT/vendor/pes2017-recomp}"
TARGET="$UPSTREAM/android/app/src/main/res"

if [[ ! -d "$TARGET" ]]; then
  echo "error: Android app resources were not found at: $TARGET" >&2
  echo "hint: clone this repository with --recurse-submodules, or pass the upstream checkout path." >&2
  exit 1
fi

while IFS= read -r -d '' source_file; do
  relative_path="${source_file#"$OVERLAY"/}"
  destination="$TARGET/$relative_path"
  mkdir -p "$(dirname "$destination")"
  cp "$source_file" "$destination"
done < <(find "$OVERLAY" -type f -print0)

echo "PES 2017 matchday UI overlay applied to:"
echo "  $TARGET"
