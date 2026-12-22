#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OVERLAY="$ROOT/ui/android-res"
UPSTREAM="${1:-$ROOT/vendor/pes2017-recomp}"
APP="$UPSTREAM/android/app"
TARGET="$APP/src/main/res"
MAIN_SOURCE="$APP/src/main/java/com/pes2017/recomp/MainActivity.kt"
STRINGS="$TARGET/values/strings.xml"
THEMES="$TARGET/values/themes.xml"
COLORS="$TARGET/values/colors.xml"

fail() {
  echo "error: $*" >&2
  exit 1
}

[[ -d "$OVERLAY" ]] || fail "UI overlay not found: $OVERLAY"
[[ -d "$TARGET" ]] || fail "Android app resources not found: $TARGET (initialize the pinned submodule first)"
[[ -f "$MAIN_SOURCE" ]] || fail "upstream MainActivity.kt is missing"
[[ -f "$STRINGS" ]] || fail "upstream strings.xml is missing"
[[ -f "$THEMES" ]] || fail "upstream themes.xml is missing"
[[ -f "$COLORS" ]] || fail "upstream colors.xml is missing"

# Refuse to apply to a different launcher contract. These IDs are read by
# MainActivity and must remain present in both alternate layouts.
for id in status footer play install select_folder entry_updates entry_quit \
          detail_title detail_text version_tag direct_launch_switch driver settings log; do
  grep -Fq "R.id.$id" "$MAIN_SOURCE" || fail "upstream launcher no longer uses expected view ID: $id"
  grep -Fq "android:id=\"@+id/$id\"" "$OVERLAY/layout/activity_main.xml" || \
    fail "landscape UI overlay is missing required view ID: $id"
  grep -Fq "android:id=\"@+id/$id\"" "$OVERLAY/layout-port/activity_main.xml" || \
    fail "portrait UI overlay is missing required view ID: $id"
done

for name in play entry_select_folder entry_install entry_settings graphics_driver \
            view_log check_updates quit_launcher direct_launch wordmark \
            detail_default_title detail_default_text; do
  grep -Fq "name=\"$name\"" "$STRINGS" || fail "upstream string resource is missing: $name"
done

grep -Fq '<style name="MenuEntry">' "$THEMES" || fail "upstream MenuEntry style is missing"

# The overlay replaces colors.xml to add its stadium palette. Verify it keeps
# every color name from upstream so settings, driver and gameplay screens do
# not lose any existing resource.
while IFS= read -r color_name; do
  [[ -n "$color_name" ]] || continue
  grep -Fq "name=\"$color_name\"" "$OVERLAY/values/colors.xml" || \
    fail "overlay colors.xml would remove upstream color: $color_name"
done < <(grep -oE 'name="[A-Za-z0-9_]+"' "$COLORS" | sed -E 's/name="([^"]+)"/\1/')

# Apply all tracked resource overrides into the real Android app module.
while IFS= read -r -d '' source_file; do
  relative_path="${source_file#"$OVERLAY"/}"
  destination="$TARGET/$relative_path"
  mkdir -p "$(dirname "$destination")"
  cp "$source_file" "$destination"
  cmp -s "$source_file" "$destination" || fail "copy verification failed: $relative_path"
done < <(find "$OVERLAY" -type f -print0)

# Apply project-owned source integrations to the pinned Android app checkout.
python3 "$ROOT/tools/integrate-upstream-android.py" "$UPSTREAM"

echo "PES 2017 matchday UI and optional Android features integrated into: $APP"
