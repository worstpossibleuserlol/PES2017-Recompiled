# PES 2017 matchday UI

## Visual direction

The launcher uses a football-game matchday presentation rather than a generic utility dashboard:

- Deep stadium navy and charcoal for the base.
- Pitch green as an environmental accent, with broadcast red for the selected action.
- Warm gold for selected-entry trim and matchday details.
- Condensed, italic, all-caps sports typography.
- Original vector artwork: floodlights, stands, pitch markings, a generic player silhouette and a match ball. No official PES logo, player likeness, or extracted game artwork is included.
- Layered stadium backdrop, menu framing, info panel, matchday heading and broadcast-style footer strip.
- No glassmorphism, chatbot motifs, AI labels, or oversized gradient cards.

## Screen layouts

- Landscape puts the command menu on the left and the stadium/matchday presentation on the right.
- Portrait stacks the same controls in a scrollable, thumb-friendly column and keeps the build/status strip visible at the bottom.
- Both layouts preserve the view IDs consumed by the upstream launcher: `play`, `select_folder`, `install`, `settings`, `driver`, `log`, `entry_updates`, `entry_quit`, `direct_launch_switch`, `version_tag`, `detail_title`, `detail_text`, `status`, and `footer`.

The UI changes Android resources only. The upstream `MainActivity` and its click handlers, game install flow, driver screen, settings screen, runtime loading, and status updates are retained.

## Integration

The source app is provided by the pinned `vendor/pes2017-recomp` submodule. The repository's `.github/workflows/android-ui-integration.yml` checks out that exact revision, verifies the expected launcher IDs/resources, copies the overlay into `android/app/src/main/res`, and runs the Android Gradle launcher/resource compilation task. This makes the UI part of the branch's automated Android validation rather than an optional, detached overlay.

For local development only, run `./tools/apply-ui-overlay.sh` after initializing the submodule. The script refuses to apply when required upstream IDs, strings, or the `MenuEntry` style have changed, and verifies each copied file.

## Verification status

The overlay is integrated into the branch's automated build-validation path. The workflow result determines whether the Android resource/Kotlin compilation passes. This is not equivalent to building the native runtime, packaging an APK, or rendering the UI on a physical device; those remain separate gates.
