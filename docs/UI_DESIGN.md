# PES 2017 matchday UI

## Visual direction

The launcher uses a football-game matchday presentation rather than a generic utility dashboard:

- Deep stadium navy and charcoal for the base.
- Pitch green as an environmental accent, with broadcast red for the selected action.
- Warm gold for selected-entry trim and matchday details.
- Condensed, italic, all-caps sports typography.
- Original vector artwork: floodlights, stands, pitch markings, a generic player silhouette and a match ball. No official PES logo, player likeness, or extracted game artwork is included.
- Layered stadium backdrop, menu framing, info panel, matchday heading, compact ARM64/Vulkan/optical-flow capability tags and broadcast-style footer strip.
- Settings uses a restrained red/gold broadcast divider rather than a full dark-theme overhaul; the original compact utility layout remains intact.
- No glassmorphism, chatbot motifs, AI labels, or oversized gradient cards.

## Orientation and layouts

All app activities, including the launcher, settings, file browser, installer, driver manager, patch manager and gameplay screen, are forced to landscape. The active launcher uses the landscape layout with the command menu on the left and stadium/matchday presentation on the right. A portrait resource fallback remains in source but cannot be selected by the app's activity orientation policy.

The launcher preserves the view IDs consumed by the upstream activity: play, select_folder, install, settings, driver, log, entry_updates, entry_quit, direct_launch_switch, version_tag, detail_title, detail_text, status, and footer.

## Integration

The source app is provided by the pinned vendor/pes2017-recomp submodule. The build workflow checks out both source submodules, applies all resources, runs the fail-closed source integration script and compiles the launcher and FusionHUD dependency. The integration script adds the optional patch manager and landscape policy without committing changes into the upstream repository.

For local development, initialize submodules and run ./tools/apply-ui-overlay.sh. It refuses to apply when expected upstream IDs, strings, styles or pinned commits have changed.

## Verification status

The workflow result is the gate for Android/Kotlin/resource compilation. It does not imply native runtime compilation, signed APK packaging, on-device rendering or gameplay validation.
